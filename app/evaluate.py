import hashlib


def bucket(flag_key, user_id):
    """Stable 0-99 bucket so a user stays in (or out of) a rollout across calls."""
    digest = hashlib.sha256(f"{flag_key}:{user_id}".encode()).hexdigest()
    return int(digest[:8], 16) % 100


def evaluate(flag, user):
    if not flag["enabled"]:
        return False
    for rule in flag.get("rules", []):
        value = user.get(rule["attribute"])
        if value is not None and str(value) in rule["values"]:
            return True
    user_id = user.get("id")
    if user_id is None:
        return flag["rollout"] == 100
    return bucket(flag["key"], str(user_id)) < flag["rollout"]
