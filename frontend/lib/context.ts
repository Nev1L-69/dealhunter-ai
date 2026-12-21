import { createContext, useContext } from "react";
import { Filters, Listing, Results, T, Workspace } from "./data";
export type Task = (
  url: string,
  method?: string,
  data?: unknown,
  message?: string,
) => Promise<boolean>;
export interface Store {
  t: T;
  data: Workspace;
  go: (path: string) => void;
  task: Task;
  compare: number[];
  toggleCompare: (key: number) => void;
  toast: (message: string) => void;
  search: (query: string, filters?: Filters) => void;
  pending: boolean;
  error: boolean;
  query: string;
  filters: Filters;
  results?: Results;
  items: Listing[];
  openImport: () => void;
}
export const Context = createContext<Store | null>(null);
export function useStore() {
  return useContext(Context)!;
}
