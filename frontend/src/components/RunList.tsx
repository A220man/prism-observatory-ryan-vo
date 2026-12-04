import { useState, useEffect } from 'react';
import { runsApi } from '../services/api';
import type { Run, RunListResponse } from '../types/run';
import './RunList.css';

interface RunListProps {
  agentId?: string;
}

export function RunList({ agentId }: RunListProps = {}) {
  const [runs, setRuns] = useState<Run[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [pagination, setPagination] = useState({
    page: 1,
    page_size: 20,
    total: 0,
    total_pages: 1,
  });
  const [sort, setSort] = useState({ sort_by: 'created_at', sort_order: 'desc' });

  const fetchRuns = async () => {
    setLoading(true);
    setError(null);
    try {
      const params = agentId
        ? { page: pagination.page, page_size: pagination.page_size, agent_id: agentId }
        : { page: pagination.page, page_size: pagination.page_size };
      const data: RunListResponse = await runsApi.list(params);
      setRuns(data.items);
      setPagination((prev) => ({
        ...prev,
        total: data.total,
        total_pages: data.total_pages,
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to fetch runs');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRuns();
  }, [pagination.page, sort, agentId]);

  const handlePageChange = (newPage: number) => {
    if (newPage >= 1 && newPage <= pagination.total_pages) {
      setPagination((prev) => ({ ...prev, page: newPage }));
    }
  };

  const handleSortChange = (newSort: string) => {
    setSort((prev) => {
      if (prev.sort_by === newSort) {
        return { ...prev, sort_order: prev.sort_order === 'desc' ? 'asc' : 'desc' };
      }
      return { ...prev, sort_by: newSort, sort_order: 'desc' };
    });
  };

  const handleDelete = async (runId: string) => {
    if (!confirm('Delete this run?')) return;
    try {
      await runsApi.delete(runId);
      fetchRuns();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete run');
    }
  };

  if (loading) {
    return <div className="run-list loading">Loading runs...</div>;
  }

  return (
    <div className="run-list">
      {error && <div className="error-message">{error}</div>}

      {runs.length === 0 ? (
        <div className="empty-state">
          No runs found.
          {agentId && <p>Run history for agent will appear here once runs are created.</p>}
        </div>
      ) : (
        <table className="run-list-table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Agent</th>
              <th>Status</th>
              <th>Command</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {runs.map((run) => (
              <tr key={run.id}>
                <td className="run-list-id">{run.id.substring(0, 8)}...</td>
                <td className="run-list-agent">{run.agent_id}</td>
                <td>
                  <span className={`status-badge status-${run.status}`}>
                    {run.status}
                  </span>
                </td>
                <td className="run-list-command">
                  {run.command ? (
                    <code title={run.command}>{run.command.substring(0, 50)}{run.command.length > 50 ? '...' : ''}</code>
                  ) : (
                    <em>—</em>
                  )}
                </td>
                <td className="run-list-date">
                  {new Date(run.created_at).toLocaleDateString()}
                </td>
                <td className="run-list-actions">
                  <button
                    onClick={() => handleDelete(run.id)}
                    className="btn btn-delete"
                    title="Delete run"
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}

      {pagination.total_pages > 1 && (
        <div className="pagination">
          <button
            onClick={() => handlePageChange(pagination.page - 1)}
            disabled={pagination.page === 1}
            className="btn btn-page"
          >
            Previous
          </button>
          <span className="page-info">
            Page {pagination.page} of {pagination.total_pages} ({pagination.total} total)
          </span>
          <button
            onClick={() => handlePageChange(pagination.page + 1)}
            disabled={pagination.page === pagination.total_pages}
            className="btn btn-page"
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}
