import { useState, useEffect, useCallback } from 'react';
import { useParams, Link } from 'react-router-dom';
import client from '../api/client';
import SentimentChart from '../components/SentimentChart';
import KeywordChart from '../components/KeywordChart';

const STATUS_STYLES = {
  pending: 'bg-gray-100 text-gray-600',
  crawling: 'bg-amber-50 text-amber-700',
  analyzing: 'bg-amber-50 text-amber-700',
  completed: 'bg-emerald-50 text-emerald-700',
  failed: 'bg-red-50 text-red-700',
};

export default function TopicDetail() {
  const { id } = useParams();

  const [topic, setTopic] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchTopic = useCallback(async () => {
    try {
      const { data } = await client.get(`/topics/${id}/`);
      setTopic(data);
      setError('');
    } catch (err) {
      console.error(err);
      setError('Failed to load topic.');
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchTopic();
  }, [fetchTopic]);

  useEffect(() => {
    if (!topic) return;

    const inProgress = ['pending', 'crawling', 'analyzing'].includes(
      topic.status
    );

    if (!inProgress) return;

    const interval = setInterval(fetchTopic, 3000);
    return () => clearInterval(interval);
  }, [topic, fetchTopic]);

  if (loading) {
    return (
      <div className="p-8 text-sm text-gray-400">
        Loading...
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-8 text-sm text-red-600">
        {error}
      </div>
    );
  }

  if (!topic) {
    return (
      <div className="p-8 text-sm text-gray-400">
        Topic not found.
      </div>
    );
  }

  const isComplete = topic.status === 'completed';
  const isFailed = topic.status === 'failed';

  const analysis = topic.analysis ?? {};
  const keywords = analysis.top_keywords ?? [];
  const clusters = analysis.clusters ?? [];

  return (
    <div className="min-h-screen bg-white">
      <header className="border-b border-gray-100 px-8 py-4">
        <Link
          to="/"
          className="text-sm text-gray-500 hover:text-gray-900"
        >
          ← Back
        </Link>
      </header>

      <main className="max-w-3xl mx-auto px-8 py-10">
        <div className="flex items-center gap-3 mb-8">
          <h1 className="text-xl font-medium text-gray-900">
            {topic.query}
          </h1>

          <span
            className={`text-xs font-medium px-2 py-1 rounded ${
              STATUS_STYLES[topic.status]
            }`}
          >
            {topic.status}
          </span>
        </div>

        {!isComplete && !isFailed && (
          <p className="text-sm text-gray-400 mb-8">
            Analysis in progress — this page will update automatically.
          </p>
        )}

        {isFailed && (
          <p className="text-sm text-red-600 mb-8">
            Analysis failed for this topic. Try creating it again.
          </p>
        )}

        {isComplete && (
          <>
            <div className="grid grid-cols-4 gap-3 mb-10">
            <StatCard label="Posts" value={topic.posts.length} />
            <StatCard
                label="Comments"
                value={topic.posts.reduce((sum, post) => sum + post.comments.length, 0)}
            />
            <StatCard
                label="Avg sentiment"
                value={`${topic.analysis.avg_sentiment >= 0 ? '+' : ''}${topic.analysis.avg_sentiment.toFixed(3)}`}
            />
            <StatCard label="Clusters" value={topic.analysis.clusters.length} />
            </div>

            <section className="mb-10">
              <h2 className="text-sm font-medium text-gray-900 mb-4">
                Sentiment
              </h2>

              <SentimentChart
                positivePct={analysis.positive_pct}
                negativePct={analysis.negative_pct}
                neutralPct={analysis.neutral_pct}
              />
            </section>

            <section className="mb-10">
              <h2 className="text-sm font-medium text-gray-900 mb-4">
                Top Keywords
              </h2>

              {keywords.length === 0 ? (
                <p className="text-sm text-gray-400">
                  No keywords available.
                </p>
              ) : (
                <KeywordChart keywords={keywords} />
              )}
            </section>

            <section className="mb-10">
              <h2 className="text-sm font-medium text-gray-900 mb-3">
                Clusters
              </h2>

              {clusters.length === 0 ? (
                <p className="text-sm text-gray-400">
                  No clusters available.
                </p>
              ) : (
                <div className="space-y-2">
                  {clusters.map((cluster) => (
                    <div
                      key={cluster.cluster_id}
                      className="border border-gray-100 rounded-md px-4 py-3"
                    >
                      <p className="text-sm font-medium text-gray-900">
                        {cluster.label}
                      </p>

                      <p className="text-xs text-gray-500">
                        {cluster.size} post
                        {cluster.size !== 1 ? 's' : ''}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </section>

            <section>
              <h2 className="text-sm font-medium text-gray-900 mb-3">
                Posts
              </h2>

              <div className="space-y-2">
                {topic.posts.map((post) => (
                  <a
                    key={post.id}
                    href={post.url}
                    target="_blank"
                    rel="noreferrer"
                    className="block border border-gray-100 rounded-md px-4 py-3 hover:border-gray-300 transition-colors"
                  >
                    <p className="text-sm font-medium text-gray-900">
                      {post.title}
                    </p>

                    <p className="text-xs text-gray-500 mt-1">
                      {post.score} points · {post.comments.length} comments
                    </p>
                  </a>
                ))}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}

function StatCard({ label, value }) {
  return (
    <div className="bg-gray-50 rounded-md p-3 inline-block min-w-[100px]">
      <p className="text-xs text-gray-500">
        {label}
      </p>

      <p className="text-lg font-medium text-gray-900 mt-0.5">
        {value}
      </p>
    </div>
  );
}