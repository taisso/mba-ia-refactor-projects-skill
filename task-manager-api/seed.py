"""Popula o banco com dados iniciais.

As senhas dos usuários de exemplo vêm do ambiente (SEED_ADMIN_PASSWORD, SEED_USER_PASSWORD,
SEED_MANAGER_PASSWORD). Sem elas, são geradas aleatoriamente e exibidas no terminal.
"""
import os
import secrets
from datetime import timedelta

from app import create_app
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utcnow


def _seed_password(env_var):
    value = os.environ.get(env_var)
    if value:
        return value, False
    return secrets.token_urlsafe(9), True


def seed_data():
    app = create_app()
    with app.app_context():
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))
        db.session.commit()

        generated = []
        users = []
        for name, email, role, env_var in (
            ("João Silva", "joao@email.com", "admin", "SEED_ADMIN_PASSWORD"),
            ("Maria Santos", "maria@email.com", "user", "SEED_USER_PASSWORD"),
            ("Pedro Oliveira", "pedro@email.com", "manager", "SEED_MANAGER_PASSWORD"),
        ):
            password, was_generated = _seed_password(env_var)
            if was_generated:
                generated.append((email, password))
            user = User(name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            users.append(user)
        db.session.commit()
        u1, u2, u3 = users

        categories = [
            Category(name="Backend", description="Tarefas de backend", color="#3498db"),
            Category(name="Frontend", description="Tarefas de frontend", color="#2ecc71"),
            Category(name="DevOps", description="Tarefas de infraestrutura", color="#e74c3c"),
            Category(name="Bug", description="Correção de bugs", color="#e67e22"),
        ]
        db.session.add_all(categories)
        db.session.commit()
        c1, c2, c3, c4 = categories

        now = utcnow()
        tasks_data = [
            {"title": "Implementar autenticação JWT", "description": "Adicionar autenticação real com JWT", "status": "pending", "priority": 1, "user_id": u1.id, "category_id": c1.id, "due_date": now - timedelta(days=3)},
            {"title": "Criar tela de login", "description": "Tela de login responsiva", "status": "in_progress", "priority": 2, "user_id": u2.id, "category_id": c2.id, "due_date": now + timedelta(days=5)},
            {"title": "Configurar CI/CD", "description": "Pipeline com GitHub Actions", "status": "done", "priority": 2, "user_id": u3.id, "category_id": c3.id, "tags": "devops,ci,github"},
            {"title": "Corrigir bug no filtro de busca", "description": "Filtro não funciona com caracteres especiais", "status": "pending", "priority": 1, "user_id": u1.id, "category_id": c4.id, "due_date": now - timedelta(days=1)},
            {"title": "Adicionar paginação na API", "description": "Endpoints retornam todos os registros", "status": "pending", "priority": 3, "user_id": u1.id, "category_id": c1.id, "due_date": now + timedelta(days=10)},
            {"title": "Escrever testes unitários", "description": "Cobertura mínima de 80%", "status": "pending", "priority": 2, "user_id": u2.id, "category_id": c1.id},
            {"title": "Documentar API com Swagger", "description": "Gerar documentação automática", "status": "cancelled", "priority": 4, "user_id": u3.id, "category_id": c1.id},
            {"title": "Refatorar models", "description": "Melhorar organização dos models", "status": "in_progress", "priority": 3, "user_id": u2.id, "category_id": c1.id, "tags": "refactor,tech-debt"},
            {"title": "Configurar monitoramento", "description": "Prometheus + Grafana", "status": "pending", "priority": 4, "user_id": u3.id, "category_id": c3.id, "due_date": now + timedelta(days=20)},
            {"title": "Melhorar validações de input", "description": "Usar marshmallow ou pydantic", "status": "pending", "priority": 3, "user_id": u1.id, "category_id": c1.id, "tags": "improvement,validation"},
        ]
        db.session.add_all(Task(**data) for data in tasks_data)
        db.session.commit()

        print("Seed concluído com sucesso!")
        print(f"  {User.count()} usuários")
        print(f"  {Category.count()} categorias")
        print(f"  {Task.count()} tasks")
        for email, password in generated:
            print(f"  senha gerada para {email}: {password}")


if __name__ == "__main__":
    seed_data()
