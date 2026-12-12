"""Admin routes for managing regular users (see docs/API_CONTRACT.md)."""
import bcrypt
from flask import Blueprint, jsonify, request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import ROLE_COMMON, Branch, User, now_utc
from app.db_session import get_db
from app.errors import APIError
from app.permissions import admin_required

# قسم الأدمن: كل روابطه تبدأ بـ /api/users (حسب العقد)
admin_users_bp = Blueprint("admin_users", __name__, url_prefix="/api/users")


def admin_user_to_dict(user):
    """Return the fields the admin screen needs (never the password hash)."""
    branch = None  # الأدمن بدون فرع
    if user.branch is not None:
        branch = {"id": user.branch.id, "name": user.branch.name}
    return {
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "branch": branch,
        # محفوظ UTC بدون منطقة، فنضيف Z حسب العقد
        "created_at": user.created_at.isoformat() + "Z",
    }


# ---------- دوال التحقق (الحارس عند الباب) ----------


def read_json():
    """Return the JSON body as a dict ({} if missing or not an object)."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


def clean_username(value):
    """Validate and return a stripped username (400 if invalid)."""
    if not isinstance(value, str) or not 3 <= len(value.strip()) <= 30:
        raise APIError(
            "invalid_input", "Username must be 3 to 30 characters.", 400
        )
    return value.strip()


def check_password(value):
    """Validate a password: 8 characters min, 72 bytes max (bcrypt)."""
    if (
        not isinstance(value, str)
        or len(value) < 8
        or len(value.encode()) > 72
    ):
        raise APIError(
            "invalid_input", "Password must be 8 to 72 bytes long.", 400
        )
    return value


def check_branch_id(value):
    """Validate that branch_id is a real integer (not a bool)."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise APIError("invalid_input", "branch_id must be an integer.", 400)
    return value


def get_target_user(session, user_id):
    """Return an active regular user, or raise 404 / 403."""
    user = session.get(User, user_id)  # يرجع None لو ما لقاه
    if user is None or user.deleted_at is not None:
        raise APIError("user_not_found", "User not found.", 404)
    if user.role != ROLE_COMMON:
        # الأدمن ما ينعدل ولا ينحذف (403 حسب العقد)
        raise APIError("forbidden", "You do not have permission.", 403)
    return user


# ---------- المسارات ----------


@admin_users_bp.get("")  # اللافتة: لازم تبقى فوق
@admin_required  # الحارس: الأدمن فقط
def list_users():
    """Return active regular users (not soft-deleted), ordered by id."""
    session = get_db()  # session هذا الطلب
    # يبني الاستعلام فقط: مستخدمون عاديون، و deleted_at فاضي = شغال
    query = (
        select(User)
        .where(User.role == ROLE_COMMON, User.deleted_at.is_(None))
        .order_by(User.id)  # ترتيب ثابت في كل مرة
    )
    users = session.scalars(query).all()  # ينفذه ويرجّع قائمة
    result = [admin_user_to_dict(u) for u in users]
    return jsonify(users=result)


@admin_users_bp.post("")
@admin_required
def create_user():
    """Create a regular user. The role is always common."""
    data = read_json()  # دائماً dict، حتى لو الجسم قائمة أو رقم
    # كل دالة تتحقق وترجّع القيمة النظيفة (أو ترفع خطأ 400)
    username = clean_username(data.get("username"))
    password = check_password(data.get("password"))
    branch_id = check_branch_id(data.get("branch_id"))

    session = get_db()

    # الفرع لازم يكون موجود (404 حسب العقد)
    if session.get(Branch, branch_id) is None:
        raise APIError("branch_not_found", "Branch not found.", 404)

    # الاسم ما يكون مستخدم، حتى لو صاحبه محذوف (409 حسب العقد)
    taken = session.scalar(select(User).where(User.username == username))
    if taken is not None:
        raise APIError("username_taken", "Username is already taken.", 409)

    # نشفّر بنفس طريقة bcrypt اللي يتحقق منها الـ login
    hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
    user = User(
        username=username,
        password_hash=hashed,
        role=ROLE_COMMON,  # الدور من السيرفر، وأي role في الطلب نتجاهله
        branch_id=branch_id,
    )
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        # احتياط: طلبين بنفس الاسم في نفس اللحظة
        session.rollback()
        raise APIError("username_taken", "Username is already taken.", 409)
    return jsonify(user=admin_user_to_dict(user)), 201


@admin_users_bp.patch("/<int:user_id>")
@admin_required
def update_user(user_id):
    """Update username, password or branch (all optional)."""
    data = read_json()  # دائماً dict، حتى لو الجسم قائمة أو رقم
    # لازم حقل واحد على الأقل من الحقول المسموحة
    if not any(f in data for f in ("username", "password", "branch_id")):
        raise APIError(
            "invalid_input", "Send at least one field to update.", 400
        )

    session = get_db()
    user = get_target_user(session, user_id)  # 404 أو 403

    if "username" in data:
        username = clean_username(data["username"])  # 400 لو غلط
        taken = session.scalar(select(User).where(User.username == username))
        # الاسم عند مستخدم ثاني (مو نفسه) -> 409
        if taken is not None and taken.id != user.id:
            raise APIError(
                "username_taken", "Username is already taken.", 409
            )
        user.username = username

    if "password" in data:
        password = check_password(data["password"])  # 400 لو غلط
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()
        user.password_hash = hashed

    if "branch_id" in data:
        branch_id = check_branch_id(data["branch_id"])  # 400 لو غلط
        # الفرع لازم يكون موجود (404)
        if session.get(Branch, branch_id) is None:
            raise APIError("branch_not_found", "Branch not found.", 404)
        user.branch_id = branch_id

    try:
        session.commit()
    except IntegrityError:
        # احتياط: تغييران لنفس الاسم في نفس اللحظة
        session.rollback()
        raise APIError("username_taken", "Username is already taken.", 409)
    session.refresh(user)  # يعيد تحميل user عشان branch ترجع بالاسم الجديد
    return jsonify(user=admin_user_to_dict(user))


@admin_users_bp.delete("/<int:user_id>")
@admin_required
def delete_user(user_id):
    """Soft delete: set deleted_at, keep the row and its history."""
    session = get_db()
    user = get_target_user(session, user_id)
    user.deleted_at = now_utc()
    session.commit()
    return jsonify(message="User deleted")
