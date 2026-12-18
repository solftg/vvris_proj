import pytest
from pydantic import ValidationError

from app.models import Ticket
from app.schemas import TicketCreate


def login(client, username="employee", password="employee"):
    response = client.post(
        "/api/login", json={"username": username, "password": password}
    )
    assert response.status_code == 200


def test_employee_creates_and_reads_own_ticket(client):
    login(client)
    response = client.post(
        "/api/tickets",
        json={
            "title": "Не работает принтер",
            "description": "Принтер в кабинете 12",
            "department_name": "ИТ",
        },
    )
    assert response.status_code == 201
    ticket_id = response.json()["id"]
    assert client.get(f"/api/tickets/{ticket_id}").status_code == 200


def test_support_changes_status(client):
    login(client)
    created = client.post(
        "/api/tickets",
        json={
            "title": "Проверка",
            "description": "Плановая проверка",
            "department_name": "АХО",
        },
    ).json()
    client.cookies.clear()
    login(client, "support", "support")
    response = client.patch(
        f"/api/tickets/{created['id']}/status", json={"status": "in_progress"}
    )
    assert response.status_code == 200
    assert response.json()["status"] == "in_progress"


def test_support_bulk_creates_tickets(client):
    login(client, "support", "support")
    csv_data = (
        "title,description,department_name\n"
        "Проверка ПК,Кабинет 12,ИТ\n"
        "Проверка шкафа,Кабинет 13,АХО\n"
    )
    response = client.post(
        "/api/tickets/bulk",
        files={"file": ("tickets.csv", csv_data, "text/csv")},
    )
    assert response.status_code == 200
    assert response.json()["created"] == 2
    assert response.json()["rejected"] == 0


def test_list_tickets_requires_login(client):
    response = client.get("/api/tickets")

    assert response.status_code == 401


def test_employee_ticket_is_saved_in_database(client, db):
    login(client)
    payload = {
        "title": "Проверка сохранения",
        "description": "Заявка должна сохраниться в базе",
        "department_name": "ИТ",
    }

    response = client.post("/api/tickets", json=payload)

    assert response.status_code == 201
    ticket = db.get(Ticket, response.json()["id"])
    assert ticket is not None
    assert ticket.title == payload["title"]
    assert ticket.department_name == payload["department_name"]


@pytest.mark.parametrize("title", ["", "x" * 201])
def test_ticket_create_rejects_invalid_title(title):
    with pytest.raises(ValidationError) as exc_info:
        TicketCreate(
            title=title,
            description="Описание",
            department_name="ИТ",
        )

    assert exc_info.value.errors()[0]["loc"] == ("title",)

