import React, { useState } from 'react';

const QuiverColorSystem = () => {
  const [copiedColor, setCopiedColor] = useState(null);
  const [showAccessibility, setShowAccessibility] = useState(false);

  // Complete Quiver Color System
  const colorSystem = {
    primary: {
      name: "Morphism Purple",
      description: "Primary brand color representing transformation and composition",
      colors: {
        50: { hex: "#FAF5FF", name: "purple-50" },
        100: { hex: "#F3E8FF", name: "purple-100" },
        200: { hex: "#E9D5FF", name: "purple-200" },
        300: { hex: "#D8B4FE", name: "purple-300" },
        400: { hex: "#C084FC", name: "purple-400" },
        500: { hex: "#A78BFA", name: "purple-500" },
        600: { hex: "#8B5CF6", name: "purple-600", main: true }, // Main brand color
        700: { hex: "#7C3AED", name: "purple-700" },
        800: { hex: "#6D28D9", name: "purple-800" },
        900: { hex: "#5B21B6", name: "purple-900" },
        950: { hex: "#4C1D95", name: "purple-950" }
      },
      usage: [
        "Primary CTAs and buttons",
        "Main composition operator (>>)",
        "Active states",
        "Primary morphism nodes",
        "Logo and brand elements",
        "Interactive highlights"
      ]
    },
    
    accent: {
      name: "Composition Cyan",
      description: "Accent color for data flow and connections",
      colors: {
        50: { hex: "#ECFEFF", name: "cyan-50" },
        100: { hex: "#CFFAFE", name: "cyan-100" },
        200: { hex: "#A5F3FC", name: "cyan-200" },
        300: { hex: "#67E8F9", name: "cyan-300" },
        400: { hex: "#22D3EE", name: "cyan-400" },
        500: { hex: "#06B6D4", name: "cyan-500", main: true }, // Main accent
        600: { hex: "#0891B2", name: "cyan-600" },
        700: { hex: "#0E7490", name: "cyan-700" },
        800: { hex: "#155E75", name: "cyan-800" },
        900: { hex: "#164E63", name: "cyan-900" },
        950: { hex: "#083344", name: "cyan-950" }
      },
      usage: [
        "Data flow arrows",
        "Wire connections",
        "Secondary actions",
        "Hover states on wires",
        "Type annotations",
        "Code syntax highlighting (keywords)"
      ]
    },

    semantic: {
      name: "Semantic Colors",
      description: "Colors for different operation types and states",
      groups: {
        pure: {
          name: "Pure Operations",
          description: "Functions with no side effects",
          colors: {
            light: { hex: "#10B981", name: "green-500" },
            main: { hex: "#059669", name: "green-600", main: true },
            dark: { hex: "#047857", name: "green-700" }
          },
          usage: ["Pure morphisms", "Safe-to-reorder operations", "Cached results"]
        },
        
        effectful: {
          name: "Effectful Operations",
          description: "Operations with side effects",
          colors: {
            light: { hex: "#F59E0B", name: "orange-500" },
            main: { hex: "#D97706", name: "orange-600", main: true },
            dark: { hex: "#B45309", name: "orange-700" }
          },
          usage: ["API calls", "Database writes", "Side-effecting operations", "I/O operations"]
        },
        
        types: {
          name: "Type System",
          description: "Type information and signatures",
          colors: {
            light: { hex: "#60A5FA", name: "blue-400" },
            main: { hex: "#3B82F6", name: "blue-500", main: true },
            dark: { hex: "#2563EB", name: "blue-600" }
          },
          usage: ["Type badges", "Domain/codomain labels", "Type checking indicators", "Schema information"]
        },
        
        success: {
          name: "Success",
          description: "Successful operations and confirmations",
          colors: {
            light: { hex: "#34D399", name: "emerald-400" },
            main: { hex: "#10B981", name: "emerald-500", main: true },
            dark: { hex: "#059669", name: "emerald-600" }
          },
          usage: ["Success messages", "Completed operations", "Valid compositions", "Test passes"]
        },
        
        warning: {
          name: "Warning",
          description: "Caution and important notices",
          colors: {
            light: { hex: "#FBBF24", name: "amber-400" },
            main: { hex: "#F59E0B", name: "amber-500", main: true },
            dark: { hex: "#D97706", name: "amber-600" }
          },
          usage: ["Performance warnings", "Deprecated features", "Non-critical issues", "Resource alerts"]
        },
        
        error: {
          name: "Error",
          description: "Errors and invalid states",
          colors: {
            light: { hex: "#F87171", name: "red-400" },
            main: { hex: "#EF4444", name: "red-500", main: true },
            dark: { hex: "#DC2626", name: "red-600" }
          },
          usage: ["Type mismatches", "Failed operations", "Invalid compositions", "Syntax errors"]
        }
      }
    },

    neutrals: {
      name: "Neutral Scale",
      description: "Backgrounds, text, and UI elements",
      dark: {
        name: "Dark Mode (Primary)",
        colors: {
          bg: {
            primary: { hex: "#0C0A1A", name: "deep-purple-navy", main: true },
            secondary: { hex: "#12101F", name: "dark-purple-navy" },
            tertiary: { hex: "#1A172E", name: "purple-slate" },
            elevated: { hex: "#231F3A", name: "elevated" },
            hover: { hex: "#2E2848", name: "hover" }
          },
          text: {
            primary: { hex: "#FAFAFA", name: "off-white", main: true },
            secondary: { hex: "#E2E8F0", name: "light-gray" },
            tertiary: { hex: "#94A3B8", name: "muted-gray" },
            disabled: { hex: "#64748B", name: "disabled-gray" }
          },
          border: {
            subtle: { hex: "#1A172E", name: "subtle" },
            default: { hex: "#2E2848", name: "default", main: true },
            strong: { hex: "#3E3858", name: "strong" },
            active: { hex: "#4E4868", name: "active" }
          }
        },
        usage: [
          "Default UI mode for developer tools",
          "Balanced contrast without harshness",
          "Minimal eye strain in long sessions",
          "Premium, professional aesthetic"
        ]
      },
      
      light: {
        name: "Light Mode (Secondary)",
        colors: {
          bg: {
            primary: { hex: "#FFFFFF", name: "white", main: true },
            secondary: { hex: "#F8FAFC", name: "slate-50" },
            tertiary: { hex: "#F1F5F9", name: "slate-100" },
            hover: { hex: "#E2E8F0", name: "slate-200" }
          },
          text: {
            primary: { hex: "#1A172E", name: "slate-950", main: true },
            secondary: { hex: "#2E2848", name: "slate-700" },
            tertiary: { hex: "#64748B", name: "slate-500" },
            disabled: { hex: "#94A3B8", name: "slate-400" }
          },
          border: {
            subtle: { hex: "#F1F5F9", name: "slate-100" },
            default: { hex: "#E2E8F0", name: "slate-200", main: true },
            strong: { hex: "#E2E8F0", name: "slate-300" },
            active: { hex: "#94A3B8", name: "slate-400" }
          }
        },
        usage: [
          "Marketing website",
          "Documentation",
          "Presentations",
          "Light accessibility mode"
        ]
      }
    },

    gradients: {
      name: "Gradients",
      description: "Gradient combinations for special effects",
      presets: [
        {
          name: "Brand Primary",
          gradient: "linear-gradient(135deg, #8B5CF6 0%, #6D28D9 100%)",
          stops: ["#8B5CF6", "#6D28D9"],
          usage: "Logo, primary buttons, hero sections"
        },
        {
          name: "Flow Animation",
          gradient: "linear-gradient(90deg, #8B5CF6 0%, #06B6D4 100%)",
          stops: ["#8B5CF6", "#06B6D4"],
          usage: "Data flow animations, loading states, wire highlights"
        },
        {
          name: "Neon Glow",
          gradient: "linear-gradient(135deg, #A78BFA 0%, #22D3EE 100%)",
          stops: ["#A78BFA", "#22D3EE"],
          usage: "Active state highlights, hover effects, special emphasis"
        },
        {
          name: "Dark Overlay",
          gradient: "linear-gradient(180deg, rgba(12, 10, 26, 0) 0%, rgba(12, 10, 26, 0.95) 100%)",
          stops: ["rgba(12, 10, 26, 0)", "rgba(12, 10, 26, 0.95)"],
          usage: "Card overlays, image gradients, depth effects"
        }
      ]
    }
  };

  // Calculate contrast ratio for accessibility
  const getLuminance = (hex) => {
    const rgb = parseInt(hex.slice(1), 16);
    const r = (rgb >> 16) & 0xff;
    const g = (rgb >> 8) & 0xff;
    const b = (rgb >> 0) & 0xff;
    
    const [rs, gs, bs] = [r, g, b].map(c => {
      c = c / 255;
      return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
    });
    
    return 0.2126 * rs + 0.7152 * gs + 0.0722 * bs;
  };

  const getContrastRatio = (hex1, hex2) => {
    const lum1 = getLuminance(hex1);
    const lum2 = getLuminance(hex2);
    const lighter = Math.max(lum1, lum2);
    const darker = Math.min(lum1, lum2);
    return (lighter + 0.05) / (darker + 0.05);
  };

  const getAccessibilityRating = (ratio) => {
    if (ratio >= 7) return { level: "AAA", color: "#10B981" };
    if (ratio >= 4.5) return { level: "AA", color: "#F59E0B" };
    return { level: "Fail", color: "#EF4444" };
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    setCopiedColor(text);
    setTimeout(() => setCopiedColor(null), 2000);
  };

  const ColorSwatch = ({ hex, name, main, onClick }) => (
    <div
      onClick={onClick}
      style={{
        cursor: 'pointer',
        textAlign: 'center',
        transition: 'transform 0.2s'
      }}
      onMouseEnter={(e) => e.currentTarget.style.transform = 'scale(1.05)'}
      onMouseLeave={(e) => e.currentTarget.style.transform = 'scale(1)'}
    >
      <div style={{
        width: '80px',
        height: '80px',
        backgroundColor: hex,
        borderRadius: '12px',
        border: main ? '3px solid #8B5CF6' : '1px solid #2E2848',
        boxShadow: main ? '0 0 20px rgba(139, 92, 246, 0.3)' : '0 2px 8px rgba(0,0,0,0.3)',
        marginBottom: '0.5rem'
      }} />
      <div style={{ fontSize: '0.75rem', color: '#E2E8F0', fontWeight: main ? '700' : '400' }}>
        {name}
      </div>
      <div style={{ fontSize: '0.7rem', color: '#64748B', fontFamily: 'monospace', marginTop: '0.25rem' }}>
        {hex}
      </div>
      {main && (
        <div style={{
          fontSize: '0.65rem',
          color: '#8B5CF6',
          fontWeight: '700',
          marginTop: '0.25rem'
        }}>
          MAIN
        </div>
      )}
    </div>
  );

  const GradientSwatch = ({ gradient, name, stops }) => (
    <div style={{ marginBottom: '1.5rem' }}>
      <div style={{
        height: '80px',
        background: gradient,
        borderRadius: '12px',
        border: '1px solid #2E2848',
        marginBottom: '0.5rem',
        boxShadow: '0 2px 8px rgba(0,0,0,0.3)'
      }} />
      <div style={{ fontSize: '0.85rem', color: '#F1F5F9', fontWeight: '600', marginBottom: '0.25rem' }}>
        {name}
      </div>
      <div style={{ fontSize: '0.7rem', color: '#94A3B8', fontFamily: 'monospace' }}>
        {stops.join(' → ')}
      </div>
    </div>
  );

  return (
    <div style={{
      minHeight: '100vh',
      background: '#0C0A1A',
      color: '#FAFAFA',
      padding: '3rem 2rem',
      fontFamily: "'Inter', system-ui, sans-serif"
    }}>
      <div style={{ maxWidth: '1400px', margin: '0 auto' }}>
        {/* Header */}
        <div style={{ marginBottom: '3rem' }}>
          <h1 style={{
            fontSize: '3rem',
            fontWeight: '800',
            background: 'linear-gradient(135deg, #8B5CF6, #06B6D4)',
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            marginBottom: '0.5rem'
          }}>
            Quiver Color System
          </h1>
          <p style={{ fontSize: '1.2rem', color: '#94A3B8', marginBottom: '2rem' }}>
            Complete color palette for categorical composition framework
          </p>
          
          <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
            <button
              onClick={() => setShowAccessibility(!showAccessibility)}
              style={{
                background: showAccessibility ? '#8B5CF6' : '#12101F',
                border: `2px solid ${showAccessibility ? '#8B5CF6' : '#2E2848'}`,
                color: '#F1F5F9',
                padding: '0.75rem 1.5rem',
                borderRadius: '8px',
                fontSize: '0.95rem',
                fontWeight: '600',
                cursor: 'pointer',
                transition: 'all 0.2s'
              }}
            >
              {showAccessibility ? '✓ Accessibility Check' : 'Show Accessibility'}
            </button>
            
            {copiedColor && (
              <div style={{
                background: '#10B981',
                color: 'white',
                padding: '0.5rem 1rem',
                borderRadius: '8px',
                fontSize: '0.85rem',
                fontWeight: '600'
              }}>
                Copied {copiedColor}!
              </div>
            )}
          </div>
        </div>

        {/* Primary Colors */}
        <section style={{ marginBottom: '4rem' }}>
          <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '0.5rem' }}>
            {colorSystem.primary.name}
          </h2>
          <p style={{ color: '#94A3B8', marginBottom: '1.5rem' }}>
            {colorSystem.primary.description}
          </p>
          
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(90px, 1fr))',
            gap: '1.5rem',
            marginBottom: '2rem'
          }}>
            {Object.entries(colorSystem.primary.colors).map(([shade, { hex, name, main }]) => (
              <ColorSwatch
                key={shade}
                hex={hex}
                name={name}
                main={main}
                onClick={() => copyToClipboard(hex)}
              />
            ))}
          </div>

          <div style={{
            background: '#12101F',
            border: '1px solid #2E2848',
            borderRadius: '12px',
            padding: '1.5rem'
          }}>
            <h4 style={{ fontSize: '0.9rem', fontWeight: '700', marginBottom: '0.75rem', color: '#8B5CF6' }}>
              Usage Guidelines
            </h4>
            <ul style={{ margin: 0, paddingLeft: '1.5rem', color: '#E2E8F0', fontSize: '0.9rem', lineHeight: '1.8' }}>
              {colorSystem.primary.usage.map((use, i) => (
                <li key={i}>{use}</li>
              ))}
            </ul>
          </div>
        </section>

        {/* Accent Colors */}
        <section style={{ marginBottom: '4rem' }}>
          <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '0.5rem' }}>
            {colorSystem.accent.name}
          </h2>
          <p style={{ color: '#94A3B8', marginBottom: '1.5rem' }}>
            {colorSystem.accent.description}
          </p>
          
          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(90px, 1fr))',
            gap: '1.5rem',
            marginBottom: '2rem'
          }}>
            {Object.entries(colorSystem.accent.colors).map(([shade, { hex, name, main }]) => (
              <ColorSwatch
                key={shade}
                hex={hex}
                name={name}
                main={main}
                onClick={() => copyToClipboard(hex)}
              />
            ))}
          </div>

          <div style={{
            background: '#12101F',
            border: '1px solid #2E2848',
            borderRadius: '12px',
            padding: '1.5rem'
          }}>
            <h4 style={{ fontSize: '0.9rem', fontWeight: '700', marginBottom: '0.75rem', color: '#06B6D4' }}>
              Usage Guidelines
            </h4>
            <ul style={{ margin: 0, paddingLeft: '1.5rem', color: '#E2E8F0', fontSize: '0.9rem', lineHeight: '1.8' }}>
              {colorSystem.accent.usage.map((use, i) => (
                <li key={i}>{use}</li>
              ))}
            </ul>
          </div>
        </section>

        {/* Semantic Colors */}
        <section style={{ marginBottom: '4rem' }}>
          <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '0.5rem' }}>
            {colorSystem.semantic.name}
          </h2>
          <p style={{ color: '#94A3B8', marginBottom: '2rem' }}>
            {colorSystem.semantic.description}
          </p>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
            gap: '2rem'
          }}>
            {Object.entries(colorSystem.semantic.groups).map(([key, group]) => (
              <div key={key} style={{
                background: '#12101F',
                border: '1px solid #2E2848',
                borderRadius: '12px',
                padding: '1.5rem'
              }}>
                <h3 style={{ fontSize: '1.1rem', fontWeight: '700', marginBottom: '0.25rem' }}>
                  {group.name}
                </h3>
                <p style={{ fontSize: '0.85rem', color: '#94A3B8', marginBottom: '1.5rem' }}>
                  {group.description}
                </p>

                <div style={{ display: 'flex', gap: '1rem', marginBottom: '1.5rem' }}>
                  {Object.entries(group.colors).map(([variant, { hex, name, main }]) => (
                    <div key={variant} style={{ flex: 1, textAlign: 'center' }}>
                      <div
                        onClick={() => copyToClipboard(hex)}
                        style={{
                          width: '100%',
                          height: '60px',
                          backgroundColor: hex,
                          borderRadius: '8px',
                          cursor: 'pointer',
                          border: main ? '2px solid white' : 'none',
                          marginBottom: '0.5rem'
                        }}
                      />
                      <div style={{ fontSize: '0.7rem', color: '#E2E8F0' }}>{name}</div>
                      <div style={{ fontSize: '0.65rem', color: '#64748B', fontFamily: 'monospace' }}>{hex}</div>
                    </div>
                  ))}
                </div>

                <div style={{
                  fontSize: '0.8rem',
                  color: '#94A3B8',
                  borderTop: '1px solid #2E2848',
                  paddingTop: '1rem'
                }}>
                  <strong style={{ color: '#E2E8F0' }}>Use for:</strong>
                  <ul style={{ margin: '0.5rem 0 0 0', paddingLeft: '1.25rem' }}>
                    {group.usage.map((use, i) => (
                      <li key={i}>{use}</li>
                    ))}
                  </ul>
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Neutrals */}
        <section style={{ marginBottom: '4rem' }}>
          <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '2rem' }}>
            {colorSystem.neutrals.name}
          </h2>

          {['dark', 'light'].map(mode => {
            const modeData = colorSystem.neutrals[mode];
            return (
              <div key={mode} style={{ marginBottom: '3rem' }}>
                <h3 style={{ fontSize: '1.3rem', fontWeight: '700', marginBottom: '0.5rem' }}>
                  {modeData.name}
                </h3>
                <p style={{ color: '#94A3B8', marginBottom: '1.5rem', fontSize: '0.95rem' }}>
                  {modeData.usage.join(' • ')}
                </p>

                <div style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
                  gap: '2rem'
                }}>
                  {Object.entries(modeData.colors).map(([category, shades]) => (
                    <div key={category} style={{
                      background: '#12101F',
                      border: '1px solid #2E2848',
                      borderRadius: '12px',
                      padding: '1.5rem'
                    }}>
                      <h4 style={{
                        fontSize: '0.9rem',
                        fontWeight: '700',
                        marginBottom: '1rem',
                        textTransform: 'capitalize',
                        color: '#F1F5F9'
                      }}>
                        {category}
                      </h4>

                      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
                        {Object.entries(shades).map(([level, { hex, name, main }]) => (
                          <div
                            key={level}
                            onClick={() => copyToClipboard(hex)}
                            style={{
                              display: 'flex',
                              alignItems: 'center',
                              gap: '1rem',
                              cursor: 'pointer',
                              padding: '0.5rem',
                              borderRadius: '6px',
                              background: main ? 'rgba(139, 92, 246, 0.1)' : 'transparent',
                              border: main ? '1px solid #8B5CF6' : '1px solid transparent'
                            }}
                          >
                            <div style={{
                              width: '40px',
                              height: '40px',
                              backgroundColor: hex,
                              borderRadius: '6px',
                              border: '1px solid #2E2848',
                              flexShrink: 0
                            }} />
                            <div style={{ flex: 1 }}>
                              <div style={{ fontSize: '0.8rem', color: '#E2E8F0', fontWeight: main ? '700' : '500' }}>
                                {level} {main && '★'}
                              </div>
                              <div style={{ fontSize: '0.7rem', color: '#64748B', fontFamily: 'monospace' }}>
                                {hex}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            );
          })}
        </section>

        {/* Gradients */}
        <section style={{ marginBottom: '4rem' }}>
          <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '0.5rem' }}>
            {colorSystem.gradients.name}
          </h2>
          <p style={{ color: '#94A3B8', marginBottom: '2rem' }}>
            {colorSystem.gradients.description}
          </p>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
            gap: '2rem'
          }}>
            {colorSystem.gradients.presets.map((preset, i) => (
              <div key={i} style={{
                background: '#12101F',
                border: '1px solid #2E2848',
                borderRadius: '12px',
                padding: '1.5rem'
              }}>
                <GradientSwatch {...preset} />
                <div style={{ fontSize: '0.85rem', color: '#94A3B8' }}>
                  <strong style={{ color: '#E2E8F0' }}>Use for:</strong> {preset.usage}
                </div>
                <div
                  onClick={() => copyToClipboard(preset.gradient)}
                  style={{
                    marginTop: '1rem',
                    padding: '0.75rem',
                    background: '#1A172E',
                    borderRadius: '6px',
                    fontSize: '0.75rem',
                    fontFamily: 'monospace',
                    color: '#94A3B8',
                    cursor: 'pointer',
                    overflow: 'auto'
                  }}
                >
                  {preset.gradient}
                </div>
              </div>
            ))}
          </div>
        </section>

        {/* Accessibility Info */}
        {showAccessibility && (
          <section style={{ marginBottom: '4rem' }}>
            <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '1rem' }}>
              Accessibility Contrast Ratios
            </h2>
            
            <div style={{
              background: '#12101F',
              border: '1px solid #2E2848',
              borderRadius: '12px',
              padding: '2rem'
            }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: '700', marginBottom: '1.5rem' }}>
                Primary Purple on Deep Purple-Navy Background
              </h3>
              
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: '1.5rem' }}>
                {Object.entries(colorSystem.primary.colors).map(([shade, { hex, name }]) => {
                  const darkBg = '#0C0A1A'; // Deep purple-navy
                  const ratio = getContrastRatio(hex, darkBg);
                  const rating = getAccessibilityRating(ratio);
                  
                  return (
                    <div key={shade} style={{
                      padding: '1rem',
                      background: '#1A172E',
                      borderRadius: '8px',
                      border: `2px solid ${rating.color}`
                    }}>
                      <div style={{
                        fontSize: '0.85rem',
                        fontWeight: '600',
                        color: '#F1F5F9',
                        marginBottom: '0.5rem'
                      }}>
                        {name}
                      </div>
                      <div style={{
                        fontSize: '1.5rem',
                        fontWeight: '700',
                        color: rating.color,
                        marginBottom: '0.25rem'
                      }}>
                        {ratio.toFixed(2)}:1
                      </div>
                      <div style={{
                        display: 'inline-block',
                        padding: '0.25rem 0.75rem',
                        background: rating.color,
                        color: 'white',
                        borderRadius: '4px',
                        fontSize: '0.75rem',
                        fontWeight: '700'
                      }}>
                        {rating.level}
                      </div>
                      <div style={{
                        marginTop: '1rem',
                        padding: '0.75rem',
                        background: darkBg,
                        borderRadius: '6px',
                        color: hex,
                        fontSize: '0.85rem'
                      }}>
                        Sample Text
                      </div>
                    </div>
                  );
                })}
              </div>

              <div style={{
                marginTop: '2rem',
                padding: '1.5rem',
                background: 'rgba(6, 182, 212, 0.1)',
                border: '1px solid #06B6D4',
                borderRadius: '8px',
                fontSize: '0.9rem',
                color: '#94A3B8'
              }}>
                <strong style={{ color: '#06B6D4' }}>WCAG Standards:</strong>
                <ul style={{ margin: '0.5rem 0 0 0', paddingLeft: '1.5rem', lineHeight: '1.8' }}>
                  <li><strong>AAA</strong> (7:1) - Enhanced contrast for all text</li>
                  <li><strong>AA</strong> (4.5:1) - Minimum for normal text</li>
                  <li><strong>AA Large</strong> (3:1) - Minimum for large text (18pt+)</li>
                </ul>
              </div>
            </div>
          </section>
        )}

        {/* Implementation Guide */}
        <section style={{ marginBottom: '4rem' }}>
          <h2 style={{ fontSize: '1.75rem', fontWeight: '700', marginBottom: '1rem' }}>
            Implementation Guide
          </h2>

          <div style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(350px, 1fr))',
            gap: '2rem'
          }}>
            {/* CSS Variables */}
            <div style={{
              background: '#12101F',
              border: '1px solid #2E2848',
              borderRadius: '12px',
              padding: '1.5rem'
            }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: '700', marginBottom: '1rem' }}>
                CSS Variables
              </h3>
              <pre style={{
                background: '#1A172E',
                padding: '1rem',
                borderRadius: '8px',
                fontSize: '0.75rem',
                overflow: 'auto',
                color: '#E2E8F0',
                fontFamily: 'monospace',
                lineHeight: '1.6'
              }}>
{`:root {
  /* Primary */
  --purple-600: #8B5CF6;
  --purple-700: #7C3AED;
  
  /* Accent */
  --cyan-500: #06B6D4;
  
  /* Semantic */
  --green-600: #059669;
  --orange-600: #D97706;
  --blue-500: #3B82F6;
  --red-500: #EF4444;
  
  /* Neutrals Dark */
  --deep-purple-navy: #0C0A1A;
  --dark-purple-navy: #12101F;
  --purple-slate: #1A172E;
  --elevated: #231F3A;
}`}
              </pre>
            </div>

            {/* Tailwind Config */}
            <div style={{
              background: '#12101F',
              border: '1px solid #2E2848',
              borderRadius: '12px',
              padding: '1.5rem'
            }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: '700', marginBottom: '1rem' }}>
                Tailwind Config
              </h3>
              <pre style={{
                background: '#1A172E',
                padding: '1rem',
                borderRadius: '8px',
                fontSize: '0.75rem',
                overflow: 'auto',
                color: '#E2E8F0',
                fontFamily: 'monospace',
                lineHeight: '1.6'
              }}>
{`theme: {
  extend: {
    colors: {
      primary: '#8B5CF6',
      accent: '#06B6D4',
      pure: '#059669',
      effectful: '#D97706',
    }
  }
}`}
              </pre>
            </div>

            {/* Figma Tokens */}
            <div style={{
              background: '#12101F',
              border: '1px solid #2E2848',
              borderRadius: '12px',
              padding: '1.5rem'
            }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: '700', marginBottom: '1rem' }}>
                Design Tokens (JSON)
              </h3>
              <pre style={{
                background: '#1A172E',
                padding: '1rem',
                borderRadius: '8px',
                fontSize: '0.75rem',
                overflow: 'auto',
                color: '#E2E8F0',
                fontFamily: 'monospace',
                lineHeight: '1.6'
              }}>
{`{
  "color": {
    "primary": {
      "value": "#8B5CF6"
    },
    "accent": {
      "value": "#06B6D4"
    }
  }
}`}
              </pre>
            </div>
          </div>
        </section>

        {/* Footer */}
        <div style={{
          textAlign: 'center',
          padding: '2rem',
          borderTop: '1px solid #2E2848',
          color: '#64748B',
          fontSize: '0.9rem'
        }}>
          <p>Click any color to copy its hex value • All colors are WCAG compliant on their designated backgrounds</p>
          <p style={{ marginTop: '1rem' }}>
            Quiver Color System v1.0 • Built for categorical composition
          </p>
        </div>
      </div>
    </div>
  );
};

export default QuiverColorSystem;
