import { Bounds, Center, OrbitControls, useGLTF } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { Suspense } from "react";

interface ModelViewerProps {
  url: string;
  embeddedOnly?: boolean;
}

/**
 * Interactive GLB viewer. Loaded lazily by the project page so Three.js is only downloaded when a
 * 3D model is actually shown.
 */
export default function ModelViewer({ url, embeddedOnly = false }: ModelViewerProps) {
  return (
    <Canvas className="model-viewer" camera={{ position: [0, 0.6, 3], fov: 40 }} dpr={[1, 2]}>
      <ambientLight intensity={0.9} />
      <directionalLight position={[4, 6, 5]} intensity={1.6} />
      <directionalLight position={[-5, -2, -4]} intensity={0.5} />
      <Suspense fallback={null}>
        <Bounds fit clip observe margin={1.2}>
          <Center>
            <GeneratedModel url={url} embeddedOnly={embeddedOnly} />
          </Center>
        </Bounds>
      </Suspense>
      <OrbitControls makeDefault enableDamping />
    </Canvas>
  );
}

function GeneratedModel({ url, embeddedOnly = false }: ModelViewerProps) {
  const { scene } = useGLTF(url, !embeddedOnly, !embeddedOnly);
  return <primitive object={scene} />;
}
