"""Only one autoscaler acts at a time: a lease in Redis.

The holder sets the key with a time to live and renews it on every
check. If it dies, the key expires and another copy (or the same one,
restarted) takes it. A copy that does not hold the lease does nothing.
Renewal and release check the holder's token, so a copy whose lease
expired cannot extend or delete another copy's lease.
"""

import uuid

import redis

KEY = "autoscaler:lease"

# Extend or delete only if the key still holds our token.
_RENEW = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('PEXPIRE', KEYS[1], ARGV[2])
end
return 0
"""
_RELEASE = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""


class Lease:
    def __init__(self, client: redis.Redis, ttl_seconds: float, token: str | None = None):
        self.redis = client
        self.ttl_ms = int(ttl_seconds * 1000)
        self.token = token or uuid.uuid4().hex
        self._renew = client.register_script(_RENEW)
        self._release = client.register_script(_RELEASE)

    def hold(self) -> bool:
        """Take the lease if it is free, or renew it if it is ours."""
        if self.redis.set(KEY, self.token, nx=True, px=self.ttl_ms):
            return True
        return bool(self._renew(keys=[KEY], args=[self.token, self.ttl_ms]))

    def release(self) -> None:
        self._release(keys=[KEY], args=[self.token])

    def holder(self) -> str | None:
        value = self.redis.get(KEY)
        return value.decode() if isinstance(value, bytes) else value
