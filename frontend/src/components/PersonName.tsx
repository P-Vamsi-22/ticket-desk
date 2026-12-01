import { useEffect, useState } from 'react';
import { getUserName } from '../api/users';
import { useSession } from '../hooks/useSession';

/**
 * "You" for the logged-in user, otherwise the person's name when the API lets us read it
 * (agents can read anyone). Employees only see their own tickets, so anyone else who
 * comments on them is support staff.
 */
export default function PersonName({ id }: { id: number }) {
  const me = useSession()?.user;
  const isMe = me?.id === id;
  const [loaded, setLoaded] = useState<{ id: number; name: string | null } | null>(null);

  useEffect(() => {
    if (isMe) return;
    let ignore = false;
    getUserName(id).then((user) => {
      if (!ignore) setLoaded({ id, name: user?.name ?? null });
    });
    return () => {
      ignore = true;
    };
  }, [id, isMe]);

  if (isMe) return <>You</>;
  if (loaded?.id === id && loaded.name) return <>{loaded.name}</>;
  if (loaded?.id === id) return <>Support team</>;
  return <>…</>;
}
