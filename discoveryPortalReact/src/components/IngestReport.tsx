import type { AddedArticle, FailedArticle } from '../hooks/articleIngest';
import styles from './IngestReport.module.css';

/**
 * Shared "added / could-not-be-ingested" report, rendered on the summary screen
 * of both the create-notebook-from-search and add-sources-to-notebook flows.
 */
export function IngestReport({
  added,
  failed,
}: {
  added: AddedArticle[];
  failed: FailedArticle[];
}) {
  return (
    <>
      {added.length > 0 && (
        <div>
          <h3 style={{ fontSize: '1rem' }}>✅ Added with no issues</h3>
          {added.map((a) => (
            <div key={a.link} className={`${styles.reportItem} ${styles.added}`}>
              <div style={{ fontWeight: 600 }}>{a.title}</div>
              <a href={a.link} target="_blank" rel="noreferrer" className={styles.articleLink}>
                {a.link}
              </a>
            </div>
          ))}
        </div>
      )}

      {failed.length > 0 && (
        <div>
          <h3 style={{ fontSize: '1rem' }}>⚠️ Could not be ingested</h3>
          {failed.map((f) => (
            <div key={f.link} className={`${styles.reportItem} ${styles.failed}`}>
              <div style={{ fontWeight: 600 }}>{f.title}</div>
              <a href={f.link} target="_blank" rel="noreferrer" className={styles.articleLink}>
                {f.link}
              </a>
              <div className={styles.reason}>Reason: {f.reason}</div>
              {f.category && f.category !== 'cancelled' && (
                <div className={styles.reason}>
                  {f.category === 'access_denied'
                    ? 'Access requires manual use. Open the publisher or use the text/file import.'
                    : f.category === 'duplicate'
                      ? 'This content is already in the notebook.'
                      : f.category === 'low_quality'
                        ? 'The page did not contain enough usable article text.'
                        : f.retryable
                          ? 'Temporary problem; this item may be retried.'
                          : 'This link is not usable as an article source.'}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </>
  );
}
