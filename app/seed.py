from passlib.context import CryptContext
from app.core.database import Base, SessionLocal, engine
from app.models import Category, Comment, Post, PostStatus, Tag, User, UserRole

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def run_seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    try:
        if db.query(User).count() > 0:
            print("Seed omitido: ya existen usuarios en la base de datos.")
            return

        admin = User(
            name="Admin TECHWARE",
            email="admin@techware.dev",
            password_hash=pwd_context.hash("Admin1234!"),
            role=UserRole.admin,
        )
        author = User(
            name="Autor Demo",
            email="author@techware.dev",
            password_hash=pwd_context.hash("Author1234!"),
            role=UserRole.author,
        )
        normal_user = User(
            name="Usuario Demo",
            email="user@techware.dev",
            password_hash=pwd_context.hash("User1234!"),
            role=UserRole.user,
        )
        db.add_all([admin, author, normal_user])
        db.flush()

        cat_backend = Category(name="Backend", slug="backend")
        cat_devops = Category(name="DevOps", slug="devops")
        db.add_all([cat_backend, cat_devops])
        db.flush()

        tag_fastapi = Tag(name="FastAPI", slug="fastapi")
        tag_sql = Tag(name="SQL", slug="sql")
        tag_jwt = Tag(name="JWT", slug="jwt")
        db.add_all([tag_fastapi, tag_sql, tag_jwt])
        db.flush()

        post_1 = Post(
            title="Arquitectura REST con FastAPI",
            slug="arquitectura-rest-con-fastapi",
            content="Guía práctica para estructurar una API por capas con autenticación JWT y RBAC.",
            status=PostStatus.published,
            author_id=author.id,
            category_id=cat_backend.id,
            tags=[tag_fastapi, tag_jwt],
        )
        post_2 = Post(
            title="Borrador: Optimización de Índices SQL",
            slug="borrador-optimizacion-indices-sql",
            content="Notas preliminares sobre planes de ejecución y paginación.",
            status=PostStatus.draft,
            author_id=author.id,
            category_id=cat_backend.id,
            tags=[tag_sql],
        )
        post_3 = Post(
            title="Despliegue Seguro sin Exponer Secretos",
            slug="despliegue-seguro-sin-exponer-secretos",
            content="Buenas prácticas de variables de entorno, CORS y health checks.",
            status=PostStatus.published,
            author_id=admin.id,
            category_id=cat_devops.id,
            tags=[tag_fastapi],
        )
        db.add_all([post_1, post_2, post_3])
        db.flush()

        comment_1 = Comment(
            content="Excelente artículo, muy claro el enfoque por capas.",
            post_id=post_1.id,
            user_id=normal_user.id,
        )
        db.add(comment_1)
        db.commit()

        print("Seed completado con éxito.")
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()