import Avatar from "boring-avatars";

const MONO = ["#0b0b0b", "#3d3d3d", "#5a5a5a", "#2e2e2e", "#7d7d7d"];

/** Avatar determinista: la misma cuenta siempre produce el mismo dibujo. */
export function UserAvatar({ name, size = 28 }: { name: string; size?: number }) {
  return <Avatar name={name} variant="bauhaus" size={size} colors={MONO} title={false} />;
}
