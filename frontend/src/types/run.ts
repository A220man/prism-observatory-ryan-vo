export interface Run {
  id: string;
  agent_id: string;
  status: 'started' | 'completed' | 'failed';
  created_at: string;
  logs: string[];
  command: string | null;
}

export interface RunCreate {
  agent_id: string;
  command?: string;
}

export interface RunListResponse {
  items: Run[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}
