"use client";

import { useMemo } from "react";

type PromptBoxProps = {
  value: string;
  onChange: (value: string) => void;
  placeholder: string;
  maxChars?: number;
};

export function PromptBox({
  value,
  onChange,
  placeholder,
  maxChars = 2000
}: PromptBoxProps) {
  const remaining = useMemo(() => maxChars - value.length, [maxChars, value.length]);

  return (
    <div className="space-y-2">
      <textarea
        className="min-h-36 w-full rounded-md border border-neutral-300 bg-white p-3 text-sm outline-none focus:border-neutral-500"
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(e.target.value.slice(0, maxChars))}
      />
      <p className="text-right text-xs text-neutral-500">
        {value.length}/{maxChars} ({remaining} restantes)
      </p>
    </div>
  );
}
