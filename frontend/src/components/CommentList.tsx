import type { Comment } from '../types/ticket';
import { formatDate } from '../utils/format';

export default function CommentList({ comments }: { comments: Comment[] }) {
  if (comments.length === 0) {
    return <p className="state">No comments yet.</p>;
  }

  return (
    <ul className="comment-list">
      {comments.map((comment) => (
        <li key={comment.id}>
          <p className="meta">
            User #{comment.author_id} · {formatDate(comment.created_at)}
          </p>
          <p>{comment.body}</p>
        </li>
      ))}
    </ul>
  );
}
