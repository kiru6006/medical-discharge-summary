import React, { useEffect, useRef } from "react";
import { Textarea } from "@/components/ui/textarea";

interface TextEditorProps {
  content: string;
  onChange: (newContent: string) => void;
  onSave?: () => void;
  onCancel?: () => void;
}

export const TextEditor: React.FC<TextEditorProps> = ({
  content,
  onChange,
  onSave,
  onCancel,
}) => {
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.focus();
      // Auto adjust height
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.max(160, textareaRef.current.scrollHeight + 10)}px`;
    }
  }, []);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.metaKey || e.ctrlKey) && e.key === "s") {
      e.preventDefault();
      onSave && onSave();
    }
    if (e.key === "Escape") {
      e.preventDefault();
      onCancel && onCancel();
    }
  };

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    onChange(e.target.value);
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.max(160, textareaRef.current.scrollHeight + 10)}px`;
    }
  };

  return (
    <div className="space-y-2">
      <Textarea
        ref={textareaRef}
        value={content}
        onChange={handleChange}
        onKeyDown={handleKeyDown}
        placeholder="Enter clinical narrative or bullet points..."
        className="w-full min-h-[160px] font-mono text-xs leading-relaxed p-3.5 bg-slate-50/50 border-slate-300 focus:bg-white focus:border-blue-500 rounded-xl transition-all shadow-inner"
      />
      <div className="flex items-center justify-between text-[11px] text-slate-400 px-1">
        <span>Formatting: Markdown supported (bold **, bullet -, quote &gt;)</span>
        <span>{content.length} characters</span>
      </div>
    </div>
  );
};
