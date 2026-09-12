import React, { useState } from "react";
import { Save, RotateCcw, AlertTriangle } from "lucide-react";
import { SummarySection } from "@/types";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

interface SectionEditorProps {
  section: SummarySection;
  onSave: (sectionKey: string, newContent: string) => Promise<void>;
  onCancel: () => void;
}

export const SectionEditor: React.FC<SectionEditorProps> = ({ section, onSave, onCancel }) => {
  const [content, setContent] = useState(section.content);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const hasVerifyTags = /\[VERIFY[^\]]*\]/.test(content);

  const handleSave = async () => {
    setSaving(true);
    setError(null);
    try {
      await onSave(section.section_key, content);
    } catch (err: any) {
      setError(err.message || "Failed to update section");
      setSaving(false);
    }
  };

  return (
    <div className="space-y-3 rounded-xl border border-blue-200 bg-blue-50/30 p-4 animate-in fade-in-50">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold text-blue-900">
          Editing Clinical Section Content
        </span>
        {hasVerifyTags && (
          <span className="flex items-center gap-1 text-[11px] font-semibold text-rose-600 bg-rose-50 px-2 py-0.5 rounded border border-rose-200">
            <AlertTriangle className="h-3 w-3" />
            Contains [VERIFY] tags — replace with verified clinical values
          </span>
        )}
      </div>

      <Textarea
        value={content}
        onChange={(e) => setContent(e.target.value)}
        rows={8}
        className="font-sans text-sm leading-relaxed bg-white border-blue-200 focus:border-blue-500"
        placeholder="Enter updated clinical section text..."
      />

      {error && (
        <p className="text-xs font-medium text-red-600 bg-red-50 p-2 rounded border border-red-200">
          {error}
        </p>
      )}

      <div className="flex items-center justify-between pt-1">
        {section.original_content && section.is_edited ? (
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setContent(section.original_content || "")}
            className="h-8 gap-1 text-xs text-slate-500 hover:text-slate-800"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset to AI Original
          </Button>
        ) : (
          <div />
        )}

        <div className="flex items-center gap-2">
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={onCancel}
            disabled={saving}
            className="h-8 text-xs"
          >
            Cancel
          </Button>
          <Button
            type="button"
            size="sm"
            onClick={handleSave}
            loading={saving}
            className="h-8 gap-1.5 text-xs bg-blue-600 hover:bg-blue-700"
          >
            <Save className="h-3.5 w-3.5" />
            Save & Update
          </Button>
        </div>
      </div>
    </div>
  );
};
