import { memo } from 'react';
import { X, Keyboard } from 'lucide-react';

interface KeyboardShortcutsPanelProps {
  isOpen: boolean;
  onClose: () => void;
}

interface Shortcut {
  keys: string[];
  description: string;
}

interface ShortcutCategory {
  category: string;
  shortcuts: Shortcut[];
}

const shortcutCategories: ShortcutCategory[] = [
  {
    category: 'History',
    shortcuts: [
      { keys: ['Ctrl', 'Z'], description: 'Undo' },
      { keys: ['Ctrl', 'Y'], description: 'Redo' },
    ],
  },
  {
    category: 'Editing',
    shortcuts: [
      { keys: ['Ctrl', 'C'], description: 'Copy selected nodes' },
      { keys: ['Ctrl', 'V'], description: 'Paste nodes' },
      { keys: ['Ctrl', 'D'], description: 'Duplicate selected nodes' },
      { keys: ['Delete'], description: 'Delete selected nodes' },
      { keys: ['Backspace'], description: 'Delete selected nodes' },
    ],
  },
  {
    category: 'Workflow',
    shortcuts: [
      { keys: ['Ctrl', '/'], description: 'Add comment node' },
      { keys: ['Ctrl', 'L'], description: 'Auto-layout workflow' },
      { keys: ['Ctrl', 'G'], description: 'Toggle grid snap' },
      { keys: ['Ctrl', 'E'], description: 'Export to image' },
    ],
  },
  {
    category: 'Help',
    shortcuts: [
      { keys: ['Ctrl', '?'], description: 'Show this help panel' },
    ],
  },
];

function KeyboardShortcutsPanel({ isOpen, onClose }: KeyboardShortcutsPanelProps) {
  if (!isOpen) return null;

  return (
    <>
      {/* Backdrop */}
      <div
        className="fixed inset-0 bg-black/50 backdrop-blur-sm z-40"
        onClick={onClose}
      />

      {/* Panel */}
      <div className="fixed top-1/2 left-1/2 transform -translate-x-1/2 -translate-y-1/2 z-50 bg-dark-bg-elevated border-2 border-dark-border rounded-lg shadow-2xl w-[600px] max-h-[80vh] overflow-y-auto">
        {/* Header */}
        <div className="sticky top-0 bg-dark-bg-elevated border-b border-dark-border px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Keyboard className="text-primary" size={24} />
            <h2 className="text-xl font-semibold text-dark-text-primary">
              Keyboard Shortcuts
            </h2>
          </div>
          <button
            onClick={onClose}
            className="text-dark-text-tertiary hover:text-dark-text-primary transition-colors"
            aria-label="Close"
          >
            <X size={20} />
          </button>
        </div>

        {/* Content */}
        <div className="px-6 py-4 space-y-6">
          {shortcutCategories.map((category) => (
            <div key={category.category}>
              <h3 className="text-sm font-semibold text-dark-text-secondary mb-3 uppercase tracking-wide">
                {category.category}
              </h3>
              <div className="space-y-2">
                {category.shortcuts.map((shortcut, idx) => (
                  <div
                    key={idx}
                    className="flex items-center justify-between py-2 px-3 rounded hover:bg-dark-bg-primary/50 transition-colors"
                  >
                    <span className="text-dark-text-primary">
                      {shortcut.description}
                    </span>
                    <div className="flex items-center gap-1">
                      {shortcut.keys.map((key, keyIdx) => (
                        <span key={keyIdx} className="flex items-center gap-1">
                          <kbd className="px-2 py-1 bg-dark-bg-primary border border-dark-border rounded text-xs font-mono text-dark-text-primary shadow-sm min-w-[2rem] text-center">
                            {key}
                          </kbd>
                          {keyIdx < shortcut.keys.length - 1 && (
                            <span className="text-dark-text-tertiary text-xs">
                              +
                            </span>
                          )}
                        </span>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>

        {/* Footer */}
        <div className="sticky bottom-0 bg-dark-bg-elevated border-t border-dark-border px-6 py-3">
          <p className="text-xs text-dark-text-tertiary text-center">
            Press <kbd className="px-1.5 py-0.5 bg-dark-bg-primary border border-dark-border rounded text-xs font-mono">Esc</kbd> or click outside to close
          </p>
        </div>
      </div>
    </>
  );
}

export default memo(KeyboardShortcutsPanel);
