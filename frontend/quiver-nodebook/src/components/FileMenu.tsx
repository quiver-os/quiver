import { X, FileText, Download, Upload, Save } from 'lucide-react';
import { RefObject } from 'react';

interface FileMenuProps {
  isOpen: boolean;
  onClose: () => void;
  onNewWorkflow: () => void;
  onSaveToFile: () => void;
  fileInputRef: RefObject<HTMLInputElement>;
  canSave: boolean;
  lastSaved: number | null;
  isSaving: boolean;
}

export function FileMenu({
  isOpen,
  onClose,
  onNewWorkflow,
  onSaveToFile,
  fileInputRef,
  canSave,
  lastSaved,
  isSaving,
}: FileMenuProps) {
  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/30 z-40 transition-opacity"
        onClick={onClose}
      />

      {/* Sidebar */}
      <div className="fixed left-0 top-0 h-full w-80 bg-dark-bg-secondary border-r border-dark-border z-50 shadow-2xl flex flex-col">
        {/* Header */}
        <div className="p-4 border-b border-dark-border flex items-center justify-between">
          <h2 className="text-dark-text-primary font-semibold text-lg">File Operations</h2>
          <button
            onClick={onClose}
            className="text-dark-text-tertiary hover:text-dark-text-primary transition-colors"
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto scrollbar-dark p-4">
          <div className="space-y-3">
            {/* New Workflow */}
            <button
              onClick={() => {
                onNewWorkflow();
                onClose();
              }}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-lg bg-dark-bg-primary hover:bg-dark-bg-tertiary border border-dark-border transition-all text-left group"
            >
              <FileText size={20} className="text-primary group-hover:scale-110 transition-transform" />
              <div className="flex-1">
                <div className="text-dark-text-primary font-medium text-sm">New Workflow</div>
                <div className="text-dark-text-tertiary text-xs">Create a blank workflow</div>
              </div>
            </button>

            {/* Export as Python */}
            <button
              onClick={() => {
                onSaveToFile();
                onClose();
              }}
              disabled={!canSave}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-lg bg-dark-bg-primary hover:bg-dark-bg-tertiary border border-dark-border transition-all text-left group disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <Download size={20} className="text-success group-hover:scale-110 transition-transform" />
              <div className="flex-1">
                <div className="text-dark-text-primary font-medium text-sm">Export as Python</div>
                <div className="text-dark-text-tertiary text-xs">Save workflow as .py file</div>
              </div>
            </button>

            {/* Load from JSON */}
            <button
              onClick={() => {
                fileInputRef.current?.click();
                onClose();
              }}
              className="w-full flex items-center gap-3 px-4 py-3 rounded-lg bg-dark-bg-primary hover:bg-dark-bg-tertiary border border-dark-border transition-all text-left group"
            >
              <Upload size={20} className="text-accent group-hover:scale-110 transition-transform" />
              <div className="flex-1">
                <div className="text-dark-text-primary font-medium text-sm">Load from JSON</div>
                <div className="text-dark-text-tertiary text-xs">Import workflow from .json file</div>
              </div>
            </button>
          </div>

          {/* Auto-save status */}
          {lastSaved && (
            <div className="mt-6 pt-6 border-t border-dark-border">
              <div className="flex items-center gap-2 text-dark-text-tertiary text-xs">
                <Save size={14} className={isSaving ? 'animate-pulse' : ''} />
                <span>
                  {isSaving
                    ? 'Saving to browser...'
                    : `Auto-saved ${new Date(lastSaved).toLocaleTimeString()}`}
                </span>
              </div>
              <div className="text-dark-text-tertiary text-xs mt-2">
                Changes are automatically saved to your browser's local storage.
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  );
}
