/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        // Primary: Morphism Purple
        primary: {
          DEFAULT: '#8B5CF6',  // purple-600 (main brand color)
          50: '#FAF5FF',
          100: '#F3E8FF',
          200: '#E9D5FF',
          300: '#D8B4FE',
          400: '#C084FC',
          500: '#A78BFA',
          600: '#8B5CF6',
          700: '#7C3AED',
          800: '#6D28D9',
          900: '#5B21B6',
          950: '#4C1D95',
        },

        // Accent: Composition Cyan
        accent: {
          DEFAULT: '#06B6D4',  // cyan-500 (main accent)
          50: '#ECFEFF',
          100: '#CFFAFE',
          200: '#A5F3FC',
          300: '#67E8F9',
          400: '#22D3EE',
          500: '#06B6D4',
          600: '#0891B2',
          700: '#0E7490',
          800: '#155E75',
          900: '#164E63',
          950: '#083344',
        },

        // Semantic: Operation Types
        pure: {
          light: '#10B981',  // green-500
          DEFAULT: '#059669',  // green-600
          dark: '#047857',  // green-700
        },
        effectful: {
          light: '#F59E0B',  // orange-500
          DEFAULT: '#D97706',  // orange-600
          dark: '#B45309',  // orange-700
        },
        types: {
          light: '#60A5FA',  // blue-400
          DEFAULT: '#3B82F6',  // blue-500
          dark: '#2563EB',  // blue-600
        },
        success: {
          light: '#34D399',  // emerald-400
          DEFAULT: '#10B981',  // emerald-500
          dark: '#059669',  // emerald-600
        },
        warning: {
          light: '#FBBF24',  // amber-400
          DEFAULT: '#F59E0B',  // amber-500
          dark: '#D97706',  // amber-600
        },
        error: {
          light: '#F87171',  // red-400
          DEFAULT: '#EF4444',  // red-500
          dark: '#DC2626',  // red-600
        },

        // Dark Mode (Primary theme) - Deep purple-navy theme
        dark: {
          bg: {
            primary: '#0C0A1A',    // deep-purple-navy
            secondary: '#12101F',  // dark-purple-navy
            tertiary: '#1A172E',   // purple-slate
            elevated: '#231F3A',   // elevated
            hover: '#2E2848',      // hover
          },
          text: {
            primary: '#FAFAFA',    // off-white
            secondary: '#E2E8F0',  // light-gray
            tertiary: '#94A3B8',   // muted-gray
            disabled: '#64748B',   // disabled-gray
          },
          border: {
            subtle: '#1A172E',     // subtle (purple-slate)
            DEFAULT: '#2E2848',    // default
            strong: '#3E3858',     // strong
            active: '#4E4868',     // active
          },
        },

        // Light Mode (Secondary theme)
        light: {
          bg: {
            primary: '#FFFFFF',    // white
            secondary: '#F8FAFC',  // slate-50
            tertiary: '#F1F5F9',   // slate-100
            hover: '#E2E8F0',      // slate-200
          },
          text: {
            primary: '#0F172A',    // slate-950
            secondary: '#334155',  // slate-700
            tertiary: '#64748B',   // slate-500
            disabled: '#94A3B8',   // slate-400
          },
          border: {
            subtle: '#F1F5F9',     // slate-100
            DEFAULT: '#E2E8F0',    // slate-200
            strong: '#CBD5E1',     // slate-300
            active: '#94A3B8',     // slate-400
          },
        },
      },
      backgroundImage: {
        'gradient-brand': 'linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)',
        'gradient-flow': 'linear-gradient(90deg, #8B5CF6 0%, #06B6D4 100%)',
        'gradient-neon': 'linear-gradient(135deg, #A78BFA 0%, #22D3EE 100%)',
        'gradient-overlay': 'linear-gradient(180deg, rgba(12, 10, 26, 0) 0%, rgba(12, 10, 26, 0.95) 100%)',
      },
    },
  },
  plugins: [],
}
