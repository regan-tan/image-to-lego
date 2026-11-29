"""Offline V8.8 poses in right-handed application axes, measured in whole LDU."""

from dataclasses import dataclass

from app.conversion.core import BrickPlacement
from app.conversion.part_coordinates import ldraw_source_frame

LDU_PER_STUD = 20
LDU_PER_PLATE = 8
HALF_STUD_LDU = LDU_PER_STUD // 2
MM_PER_LDU = 0.4
POSE_SCHEMA = "geometry-first-v8.8-physical-ldu-v1"

Vector = tuple[int, int, int]
Matrix = tuple[Vector, Vector, Vector]
type Point[T: (int, float)] = tuple[T, T, T]

IDENTITY: Matrix = ((1, 0, 0), (0, 1, 0), (0, 0, 1))
UPRIGHT: dict[int, Matrix] = {
    0: IDENTITY,
    90: ((0, 1, 0), (-1, 0, 0), (0, 0, 1)),
    180: ((-1, 0, 0), (0, -1, 0), (0, 0, 1)),
    270: ((0, -1, 0), (1, 0, 0), (0, 0, 1)),
}
# Both basis changes preserve handedness. For longitudinal LDraw +Z parts
# the historical exporter puts source +X along local -Y.
LDRAW_X_TO_LOCAL: Matrix = ((1, 0, 0), (0, 0, 1), (0, -1, 0))
LDRAW_Z_TO_LOCAL: Matrix = ((0, 0, 1), (-1, 0, 0), (0, -1, 0))
LOCAL_TO_LDRAW: Matrix = ((1, 0, 0), (0, 0, -1), (0, 1, 0))


def rotate[T: (int, float)](matrix: Matrix, point: Point[T]) -> Point[T]:
    a, b, c = matrix
    x, y, z = point
    return (
        a[0] * x + a[1] * y + a[2] * z,
        b[0] * x + b[1] * y + b[2] * z,
        c[0] * x + c[1] * y + c[2] * z,
    )


def determinant(matrix: Matrix) -> int:
    (a, b, c), (d, e, f), (g, h, i) = matrix
    return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def compose(left: Matrix, right: Matrix) -> Matrix:
    columns = (
        (right[0][0], right[1][0], right[2][0]),
        (right[0][1], right[1][1], right[2][1]),
        (right[0][2], right[1][2], right[2][2]),
    )
    a, b, c = (rotate(left, column) for column in columns)
    return (a[0], b[0], c[0]), (a[1], b[1], c[1]), (a[2], b[2], c[2])


def grid_to_ldu(point: tuple[float, float, float]) -> Vector:
    x, y, z = point
    scaled = x * LDU_PER_STUD, y * LDU_PER_STUD, z * LDU_PER_PLATE
    if not all(float(value).is_integer() for value in scaled):
        raise ValueError("Point cannot be represented exactly in whole LDU.")
    return int(scaled[0]), int(scaled[1]), int(scaled[2])


@dataclass(frozen=True, slots=True)
class Pose:
    translation: Vector
    rotation: Matrix = IDENTITY

    def __post_init__(self) -> None:
        if len(self.translation) != 3 or any(type(value) is not int for value in self.translation):
            raise ValueError("Translation must use three whole LDU coordinates.")
        if (
            len(self.rotation) != 3
            or any(len(row) != 3 for row in self.rotation)
            or any(type(value) is not int for row in self.rotation for value in row)
            or any(sum(abs(value) for value in row) != 1 for row in self.rotation)
            or determinant(self.rotation) != 1
        ):
            raise ValueError("Rotation must be a proper signed permutation.")

    def point[T: (int, float)](self, local: Point[T]) -> Point[T]:
        x, y, z = rotate(self.rotation, local)
        tx, ty, tz = self.translation
        return x + tx, y + ty, z + tz


@dataclass(frozen=True, slots=True)
class PhysicalPlacement:
    part_id: str
    ldraw_id: str
    color_id: str
    pose: Pose
    source_origin: Vector
    source_basis: Matrix = LDRAW_X_TO_LOCAL

    def ldraw_pose(self) -> Pose:
        """Map the authentic source directly to the exported LDraw world."""
        return Pose(
            rotate(LOCAL_TO_LDRAW, self.pose.point(self.source_origin)),
            compose(LOCAL_TO_LDRAW, compose(self.pose.rotation, self.source_basis)),
        )

    def type_one(self) -> str:
        export = self.ldraw_pose()
        fields = (*export.translation, *(value for row in export.rotation for value in row))
        color = self.color_id.removeprefix("ldraw:")
        return f"1 {color} {' '.join(map(str, fields))} {self.ldraw_id}.dat"


def adapt_legacy(placement: BrickPlacement, color_id: str) -> PhysicalPlacement:
    """Exactly preserve the historical placement transform and type-1 export."""
    part = placement.brick_type
    position = placement.position
    rotation = UPRIGHT.get(placement.orientation_degrees)
    if rotation is None:
        raise ValueError("Unsupported legacy rotation.")
    length = part.length_studs * LDU_PER_STUD
    width = part.width_studs * LDU_PER_STUD
    shift_x, shift_y = {
        0: (0, 0),
        90: (0, length),
        180: (length, width),
        270: (width, 0),
    }[placement.orientation_degrees]
    frame = ldraw_source_frame(part.part_id)
    if frame.long_axis == "z" and part.part_id not in {"4286", "11477", "3040b"}:
        raise ValueError("Unsupported legacy LDraw orientation.")
    source_origin = grid_to_ldu(frame.ldraw_origin_in_part_local)
    if part.part_id == "15068":
        # Match the historical type-1 origin override.
        source_origin = (LDU_PER_STUD, LDU_PER_STUD, 0)
    return PhysicalPlacement(
        part.part_id,
        part.ldraw_id or part.part_id,
        color_id,
        Pose(
            (
                position.x * LDU_PER_STUD + shift_x,
                position.y * LDU_PER_STUD + shift_y,
                position.z * LDU_PER_PLATE,
            ),
            rotation,
        ),
        source_origin,
        LDRAW_Z_TO_LOCAL if frame.long_axis == "z" else LDRAW_X_TO_LOCAL,
    )
