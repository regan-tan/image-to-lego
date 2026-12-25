import { Edges } from "@react-three/drei";
import { DoubleSide } from "three";

import type { PlacementBuildStage } from "../legoBuildInstructions";
import {
  sharedPartRenderGeometry,
  placementRenderOffset,
  isSpecialisedPlacement,
  placementRenderGeometry,
  rectangularStudRenderPositions,
  STUD_HEIGHT_UNITS,
} from "../legoRenderGeometry";
import { legoColorHex } from "../legoColors";
import type { LegoModel } from "../schemas/legoModels";

const OUTLINE_COLOR = "#2677d8";
const STUD_RADIUS_UNITS = 0.3;

interface LegoPartMeshProps {
  model: LegoModel;
  placement: LegoModel["placements"][number];
  stage?: PlacementBuildStage;
}

/** Renders one placement through the canonical detailed-asset or procedural fallback path. */
export function LegoPartMesh({ model, placement, stage }: LegoPartMeshProps) {
  const isPreviousStep = stage === "previous";
  const isCurrentStep = stage === "current";
  const generatedGeometry = sharedPartRenderGeometry(placement, model.metadata.placementRepresentation);
  const color = placement.colorHex ?? legoColorHex(placement.color);
  const opacity = isPreviousStep ? 0.38 : 1;

  if (generatedGeometry !== null) {
    return (
      <mesh position={placementRenderOffset(placement, model)} castShadow receiveShadow>
        <primitive object={generatedGeometry} attach="geometry" dispose={null} />
        <LegoMaterial color={color} isCurrentStep={isCurrentStep} opacity={opacity} />
        <PieceOutline opacity={opacity} />
      </mesh>
    );
  }

  const brick = placementRenderGeometry(placement, model);
  if (isSpecialisedPlacement(placement)) {
    return <mesh position={brick.center}>
      <boxGeometry args={brick.size} />
      <meshBasicMaterial color="#d97706" wireframe />
    </mesh>;
  }
  const studs = rectangularStudRenderPositions(placement, model);
  return (
    <group>
      <mesh position={brick.center} castShadow receiveShadow>
        <boxGeometry args={brick.size} />
        <LegoMaterial color={color} isCurrentStep={isCurrentStep} opacity={opacity} />
        <PieceOutline opacity={opacity} />
      </mesh>
      {studs.map((stud, index) => (
        <mesh key={index} position={stud.center} castShadow receiveShadow>
          <cylinderGeometry args={[STUD_RADIUS_UNITS, STUD_RADIUS_UNITS, STUD_HEIGHT_UNITS, 16]} />
          <LegoMaterial color={color} isCurrentStep={isCurrentStep} opacity={opacity} />
        </mesh>
      ))}
    </group>
  );
}

function LegoMaterial({ color, isCurrentStep, opacity }: { color: string; isCurrentStep: boolean; opacity: number }) {
  return (
    <meshStandardMaterial
      color={color}
      emissive={isCurrentStep ? "#f5c542" : "#000000"}
      emissiveIntensity={isCurrentStep ? 0.28 : 0}
      roughness={0.42}
      metalness={0.05}
      transparent={opacity < 1}
      opacity={opacity}
      depthWrite={opacity === 1}
      side={DoubleSide}
    />
  );
}

function PieceOutline({ opacity }: { opacity: number }) {
  return <Edges color={OUTLINE_COLOR} lineWidth={1.25} transparent={opacity < 1} opacity={opacity < 1 ? 0.72 : 0.92} depthWrite={false} />;
}
