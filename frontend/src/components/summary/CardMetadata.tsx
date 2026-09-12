import React from "react";
import { Edit2, FileText, FormInput, Table, ShieldAlert } from "lucide-react";
import { format } from "date-fns";

interface CardMetadataProps {
  sortOrder: number;
  sectionFormat?: string;
  isEdited?: boolean;
  editedAt?: string | null;
  flagsCount?: number;
}

export const CardMetadata: React.FC<CardMetadataProps> = ({
  sortOrder,
  sectionFormat = "text",
  isEdited,
  editedAt,
  flagsCount = 0,
}) => {
  const getFormatIcon = () => {
    switch (sectionFormat) {
      case "table":
        return <Table className="h-3 w-3 text-indigo-500" />;
      case "structured_form":
        return <FormInput className="h-3 w-3 text-purple-500" />;
      case "text":
      default:
        return <FileText className="h-3 w-3 text-slate-500" />;
    }
  };

  const getFormatLabel = () => {
    switch (sectionFormat) {
      case "table":
        return "Table";
      case "structured_form":
        return "Structured Form";
      case "text":
      default:
        return "Text";
    }
  };

  return (
    <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-500">
      <span className="flex h-5 w-5 items-center justify-center rounded-md bg-slate-100 font-bold text-slate-700 text-[10px]">
        #{sortOrder}
      </span>

      <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-slate-100/80 text-slate-600 border border-slate-200">
        {getFormatIcon()}
        <span>{getFormatLabel()}</span>
      </span>

      {isEdited && (
        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-blue-50 text-blue-700 border border-blue-200 font-medium">
          <Edit2 className="h-2.5 w-2.5" />
          Edited {editedAt ? format(new Date(editedAt), "HH:mm") : ""}
        </span>
      )}

      {flagsCount > 0 && (
        <span className="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-rose-50 text-rose-700 border border-rose-200 font-semibold">
          <ShieldAlert className="h-2.5 w-2.5 text-rose-600" />
          {flagsCount} [VERIFY]
        </span>
      )}
    </div>
  );
};
