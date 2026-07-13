import { useState, useEffect, useCallback } from 'react';
import { Link } from 'react-router-dom';
import client from '../api/client';
import { useAuth } from '../context/AuthContext';

const STATUS_STYLES = {
  pending: 'bg-gray-100 text-gray-600',
  crawling: 'bg-amber-50 text-amber-700',
  analyzing: 'bg-amber-50 text-amber-700',
  completed: 'bg-emerald-50 text-emerald-700',
  failed: 'bg-red-50 text-red-700',
};

export default function Dashboard() {
  const [topics, setTopics] = useState([]);
  const [query, setQuery] = useState('');
  const [creating, setCreating] = useState(false);
  const [loading, setLoading] = useState(true);
  const { logout } = useAuth();

  const fetchTopics = useCallback(async () => {
    const { data } = await client.get('/topics/');
    setTopics(data);
    setLoading(false);
  }, []);

  useEffect(() => {
    fetchTopics();
  }, [fetchTopics]);

  // Poll every 3s only while any topic is still in progress
  useEffect(() => {
    const inProgress = topics.some((t) =>
      ['pending', 'crawling', 'analyzing'].includes(t.status)
    );
    if (!inProgress) return;

    const interval = setInterval(fetchTopics, 3000);
    return () => clearInterval(interval);
  }, [topics, fetchTopics]);

  const handleCreate = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setCreating(true);
    try {
      await client.post('/topics/', { query });
      setQuery('');
      await fetchTopics();
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-gray-100 px-8 py-4 flex items-center justify-between">
        <h1 className="text-lg font-medium text-gray-900">Topic Analyzer</h1>
        <button onClick={logout} className="text-sm text-gray-500 hover:text-gray-900">
          Sign out
        </button>
      </header>

      <main className="max-w-2xl mx-auto px-8 py-10">
        <form onSubmit={handleCreate} className="flex gap-2 mb-10">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search a topic, e.g. AI regulation"
            className="flex-1 border border-gray-200 rounded-md px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-gray-400"
          />
          <button
            type="submit"
            disabled={creating}
            className="bg-gray-900 text-white text-sm font-medium rounded-md px-4 py-2 hover:bg-gray-800 disabled:opacity-50"
          >
            {creating ? 'Starting…' : 'Analyze'}
          </button>
        </form>

        {loading ? (
          <p className="text-sm text-gray-400">Loading…</p>
        ) : topics.length === 0 ? (
          <p className="text-sm text-gray-400">No topics yet — search one above.</p>
        ) : (
          <ul className="space-y-2">
            {topics.map((topic) => (
              <li key={topic.id}>
                <Link
                  to={`/topics/${topic.id}`}
                  className="flex items-center justify-between border border-gray-100 rounded-md px-4 py-3 hover:border-gray-300 transition-colors"
                >
                  <span className="text-sm font-medium text-gray-900">{topic.query}</span>
                  <span
                    className={`text-xs font-medium px-2 py-1 rounded ${STATUS_STYLES[topic.status]}`}
                  >
                    {topic.status}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </main>
    </div>
  );
}