"""Popula o banco com dados iniciais.

Senhas das contas: variáveis SEED_ADMIN_PASSWORD, SEED_USER_PASSWORD e SEED_MANAGER_PASSWORD.
Sem elas, uma senha aleatória é gerada e exibida uma única vez neste terminal.
"""
import os
import secrets
from datetime import timedelta

from app import create_app
from config.constants import ROLE_ADMIN, ROLE_MANAGER, ROLE_USER
from database import db
from models.category import Category
from models.task import Task
from models.user import User
from utils.time import utc_now

SEED_USERS = (
    ("João Silva", "joao@email.com", ROLE_ADMIN, "SEED_ADMIN_PASSWORD"),
    ("Maria Santos", "maria@email.com", ROLE_USER, "SEED_USER_PASSWORD"),
    ("Pedro Oliveira", "pedro@email.com", ROLE_MANAGER, "SEED_MANAGER_PASSWORD"),
)

SEED_CATEGORIES = (
    ("Backend", "Tarefas de backend", "#3498db"),
    ("Frontend", "Tarefas de frontend", "#2ecc71"),
    ("DevOps", "Tarefas de infraestrutura", "#e74c3c"),
    ("Bug", "Correção de bugs", "#e67e22"),
)


def seed_data():
    app = create_app()
    with app.app_context():
        for model in (Task, User, Category):
            db.session.execute(db.delete(model))
        db.session.commit()

        generated = []
        users = []
        for name, email, role, env_var in SEED_USERS:
            password = os.environ.get(env_var)
            if not password:
                password = secrets.token_urlsafe(12)
                generated.append((email, password))
            user = User(name=name, email=email, role=role)
            user.set_password(password)
            db.session.add(user)
            users.append(user)
        db.session.commit()
        joao, maria, pedro = users

        categories = [Category(name=n, description=d, color=c) for n, d, c in SEED_CATEGORIES]
        db.session.add_all(categories)
        db.session.commit()
        backend, frontend, devops, bug = categories

        now = utc_now()
        tasks_data = [
            {'title': 'Implementar autenticação JWT', 'description': 'Adicionar autenticação real com JWT', 'status': 'pending', 'priority': 1, 'user_id': joao.id, 'category_id': backend.id, 'due_date': now - timedelta(days=3)},
            {'title': 'Criar tela de login', 'description': 'Tela de login responsiva', 'status': 'in_progress', 'priority': 2, 'user_id': maria.id, 'category_id': frontend.id, 'due_date': now + timedelta(days=5)},
            {'title': 'Configurar CI/CD', 'description': 'Pipeline com GitHub Actions', 'status': 'done', 'priority': 2, 'user_id': pedro.id, 'category_id': devops.id, 'tags': 'devops,ci,github'},
            {'title': 'Corrigir bug no filtro de busca', 'description': 'Filtro não funciona com caracteres especiais', 'status': 'pending', 'priority': 1, 'user_id': joao.id, 'category_id': bug.id, 'due_date': now - timedelta(days=1)},
            {'title': 'Adicionar paginação na API', 'description': 'Endpoints retornam todos os registros', 'status': 'pending', 'priority': 3, 'user_id': joao.id, 'category_id': backend.id, 'due_date': now + timedelta(days=10)},
            {'title': 'Escrever testes unitários', 'description': 'Cobertura mínima de 80%', 'status': 'pending', 'priority': 2, 'user_id': maria.id, 'category_id': backend.id},
            {'title': 'Documentar API com Swagger', 'description': 'Gerar documentação automática', 'status': 'cancelled', 'priority': 4, 'user_id': pedro.id, 'category_id': backend.id},
            {'title': 'Refatorar models', 'description': 'Melhorar organização dos models', 'status': 'in_progress', 'priority': 3, 'user_id': maria.id, 'category_id': backend.id, 'tags': 'refactor,tech-debt'},
            {'title': 'Configurar monitoramento', 'description': 'Prometheus + Grafana', 'status': 'pending', 'priority': 4, 'user_id': pedro.id, 'category_id': devops.id, 'due_date': now + timedelta(days=20)},
            {'title': 'Melhorar validações de input', 'description': 'Usar marshmallow ou pydantic', 'status': 'pending', 'priority': 3, 'user_id': joao.id, 'category_id': backend.id, 'tags': 'improvement,validation'},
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
