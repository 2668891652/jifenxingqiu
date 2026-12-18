"""统一分页。"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session


def paginate(db: Session, stmt, page: int, size: int):
    count_stmt = select(func.count()).select_from(stmt.order_by(None).subquery())
    total = int(db.scalar(count_stmt) or 0)
    items = db.scalars(stmt.offset((page - 1) * size).limit(size)).all()
    pages = (total + size - 1) // size if total else 0
    return items, {"total": total, "page": page, "size": size, "pages": pages}
