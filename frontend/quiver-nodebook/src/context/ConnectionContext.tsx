import { createContext, useContext, useState, ReactNode } from 'react';

interface ConnectionState {
  nodeId: string | null;
  handleId: string | null;
  handleType: 'source' | 'target' | null;
}

interface ConnectionContextValue {
  connectionState: ConnectionState;
  setConnectionState: (state: ConnectionState) => void;
}

const ConnectionContext = createContext<ConnectionContextValue>({
  connectionState: { nodeId: null, handleId: null, handleType: null },
  setConnectionState: () => {},
});

export function ConnectionProvider({ children }: { children: ReactNode }) {
  const [connectionState, setConnectionState] = useState<ConnectionState>({
    nodeId: null,
    handleId: null,
    handleType: null,
  });

  return (
    <ConnectionContext.Provider value={{ connectionState, setConnectionState }}>
      {children}
    </ConnectionContext.Provider>
  );
}

export function useConnection() {
  return useContext(ConnectionContext);
}
