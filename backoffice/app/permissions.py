"""Role checks for routes: admin only or common user only."""
from functools import wraps

from flask_login import current_user, login_required

from app.errors import APIError


def role_required(role):
    """Build a decorator that allows only users with this role."""
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapper(*args, **kwargs):
            if current_user.role != role:
                raise APIError(
                    "forbidden", "You do not have permission.", 403
                )
            return view(*args, **kwargs)
        return wrapper
    return decorator


admin_required = role_required("admin")
common_required = role_required("common")
