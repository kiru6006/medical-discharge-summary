import React from "react";
import { Patient360CategoryItem } from "@/types";

interface CategorySidebar360Props {
  groupedCategories: Array<[string, Patient360CategoryItem[]]>;
  activeCategory: string;
  onSelectCategory: (categoryId: string) => void;
}

const ALWAYS_HIGHLIGHTED = new Set([
  "overview",
  "clinical_documents",
  "longitudinal_timeline",
  "ai_verification",
  "physician_review",
]);

export const CategorySidebar360: React.FC<CategorySidebar360Props> = ({
  groupedCategories,
  activeCategory,
  onSelectCategory,
}) => {
  return (
    <>
      <div className="lg:hidden bg-white border border-slate-200 rounded-xl p-3 shadow-sm">
        <label className="block text-[11px] font-bold uppercase text-slate-500 mb-1">
          Patient 360° Clinical Category (31 Sections)
        </label>
        <select
          value={activeCategory}
          onChange={(e) => onSelectCategory(e.target.value)}
          className="w-full border border-slate-300 rounded-lg px-3 py-2 text-xs font-semibold text-slate-900"
        >
          {groupedCategories.map(([groupName, items]) => (
            <optgroup key={groupName} label={groupName}>
              {items.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.order}. {c.label} {c.fact_count > 0 ? `(${c.fact_count})` : ""}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </div>

      <aside className="hidden lg:block w-72 shrink-0 bg-white border border-slate-200 rounded-2xl p-3 shadow-sm max-h-[calc(100vh-140px)] overflow-y-auto sticky top-4 space-y-4">
        {groupedCategories.map(([groupName, items]) => (
          <div key={groupName} className="space-y-1">
            <div className="px-2.5 text-[10px] font-extrabold uppercase tracking-wider text-slate-400">
              {groupName}
            </div>
            {items.map((cat) => {
              const active = activeCategory === cat.id;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => onSelectCategory(cat.id)}
                  className={`w-full flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg text-left text-xs transition-colors ${
                    active
                      ? "bg-blue-600 text-white font-bold shadow-sm"
                      : cat.has_data || ALWAYS_HIGHLIGHTED.has(cat.id)
                      ? "text-slate-800 hover:bg-slate-100 font-medium"
                      : "text-slate-400 hover:bg-slate-50"
                  }`}
                >
                  <span className="truncate">
                    <span className={active ? "text-blue-200 mr-1" : "text-slate-400 mr-1"}>
                      {cat.order}.
                    </span>
                    {cat.label}
                  </span>
                  <span className="flex items-center gap-1 shrink-0">
                    {cat.pending_review_count > 0 && (
                      <span
                        title={`${cat.pending_review_count} pending review`}
                        className={`w-2 h-2 rounded-full ${active ? "bg-amber-300" : "bg-amber-500"}`}
                      />
                    )}
                    {cat.fact_count > 0 && (
                      <span
                        className={`px-1.5 py-0.2 rounded text-[10px] font-bold ${
                          active ? "bg-blue-700 text-white" : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {cat.fact_count}
                      </span>
                    )}
                  </span>
                </button>
              );
            })}
          </div>
        ))}
      </aside>
    </>
  );
};
