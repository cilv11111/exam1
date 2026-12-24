interface Props {
  on: boolean;
  label: string;
  icon: string;
  onClick: () => void;
}

export default function TogglePill({ on, label, icon, onClick }: Props) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-pressed={on}
      className={`flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs transition ${
        on
          ? "border-[#4f6ef7] bg-[#4f6ef7]/15 text-[#9db4ff]"
          : "border-[#2c3038] text-neutral-400 hover:border-[#3a3f4b] hover:text-neutral-200"
      }`}
    >
      <span>{icon}</span>
      {label}
    </button>
  );
}
