import type { Comment } from '../types/ticket';
import { formatDate } from '../utils/format';
import PersonName from './PersonName';

export default function CommentList({ comments }: { comments: Comment[] }) {
  if (comments.length === 0) {
    return <p className="state">No comments yet. Add the first update below.</p>;
  }

  return (
    <ol className="comment-list">
      {comments.map((comment) => (
        <li key={comment.id}>
          <p className="comment-meta">
            <strong>
              <PersonName id={comment.author_id} />
            </strong>
            <time dateTime={comment.created_at}>{formatDate(comment.created_at)}</time>
          </p>
          <p className="comment-body">{comment.body}</p>
        </li>
      ))}
    </ol>
  );
}
