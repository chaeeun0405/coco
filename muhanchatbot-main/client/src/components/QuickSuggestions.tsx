import { Button } from "@/components/ui/button";

export type QuickSuggestionsProps = {
  suggestions: string[];
  onSelect: (s: string) => void;
};

export function QuickSuggestions({ suggestions, onSelect }: QuickSuggestionsProps) {
  if (!suggestions || suggestions.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-2">
      {suggestions.map((s, idx) => (
        <Button
          key={`${s}-${idx}`}
          type="button"
          variant="secondary"
          size="sm"
          onClick={() => onSelect(s)}
        >
          {s}
        </Button>
      ))}
    </div>
  );
}
