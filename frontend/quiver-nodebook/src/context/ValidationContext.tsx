import { createContext, useContext, type ReactNode } from 'react';
import type { ValidationResult } from '../hooks/useWorkflowValidation';

interface ValidationContextValue {
  validation: ValidationResult;
}

const ValidationContext = createContext<ValidationContextValue | null>(null);

export function ValidationProvider({
  children,
  validation,
}: {
  children: ReactNode;
  validation: ValidationResult;
}) {
  return (
    <ValidationContext.Provider value={{ validation }}>
      {children}
    </ValidationContext.Provider>
  );
}

export function useValidation() {
  const context = useContext(ValidationContext);
  if (!context) {
    throw new Error('useValidation must be used within ValidationProvider');
  }
  return context.validation;
}
