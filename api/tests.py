import os
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import CommandError, call_command
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient, APITestCase

from .models import Persona, Proyecto, Sprint, Tarea


class EnsureApiUserCommandTests(TestCase):
    def test_creates_user_once_without_resetting_existing_password(self):
        configured = {
            "DJANGO_API_USERNAME": "postman-test",
            "DJANGO_API_PASSWORD": "ConfiguredPassword123!",
        }
        with patch.dict(os.environ, configured):
            call_command("ensure_api_user")
            user = get_user_model().objects.get(username="postman-test")
            self.assertTrue(user.check_password("ConfiguredPassword123!"))

            user.set_password("ManuallyChangedPassword123!")
            user.save()
            call_command("ensure_api_user")
            user.refresh_from_db()

        self.assertEqual(
            get_user_model().objects.filter(username="postman-test").count(),
            1,
        )
        self.assertTrue(user.check_password("ManuallyChangedPassword123!"))

    def test_skips_when_credentials_are_not_configured(self):
        with patch.dict(
            os.environ,
            {"DJANGO_API_USERNAME": "", "DJANGO_API_PASSWORD": ""},
        ):
            call_command("ensure_api_user")

        self.assertFalse(
            get_user_model().objects.filter(username="postman-test").exists()
        )

    def test_rejects_partial_credentials(self):
        with patch.dict(
            os.environ,
            {"DJANGO_API_USERNAME": "postman-test", "DJANGO_API_PASSWORD": ""},
        ):
            with self.assertRaises(CommandError):
                call_command("ensure_api_user")


class TareaCrudTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="api-user",
            password="TestPassword123!",
        )
        self.persona = Persona.objects.create(
            nombre="Luis",
            correo="luis@example.com",
        )
        self.project = Proyecto.objects.create(nombre="Proyecto de pruebas")
        self.sprint = Sprint.objects.create(
            proyecto=self.project,
            nombre="Sprint de pruebas",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 14),
        )

    def test_create_task(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(
            "/api/tareas/",
            {
                "codigo": "TF-001",
                "titulo": "Estudiar Django",
                "alcance": "Crear el primer endpoint",
                "sprint": self.sprint.id,
                "responsable": self.persona.id,
                "autor": self.persona.id,
                "completada": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Tarea.objects.count(), 1)
        self.assertEqual(response.json()["sprint"], self.sprint.id)
        self.assertEqual(response.json()["proyecto_id"], self.project.id)

    def test_create_task_requires_authentication(self):
        response = self.client.post(
            "/api/tareas/",
            {"codigo": "TF-002", "titulo": "Tarea protegida"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_create_task_requires_sprint(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/tareas/",
            {"codigo": "TF-008", "titulo": "Tarea sin sprint"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("sprint", response.json())

    def test_create_task_accepts_empty_optional_dates_and_relations(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/tareas/",
            {
                "codigo": "TF-NULL-001",
                "titulo": "Tarea sin fechas ni personas asignadas",
                "sprint": self.sprint.id,
                "fecha_inicio": None,
                "fecha_entrega": None,
                "responsable": None,
                "autor": None,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertIsNone(response.json()["fecha_inicio"])
        self.assertIsNone(response.json()["fecha_entrega"])

    def test_list_tasks(self):
        Tarea.objects.create(
            codigo="TF-003",
            titulo="Leer documentación",
            sprint=self.sprint,
        )

        response = self.client.get("/api/tareas/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["results"]), 1)

    def test_list_tasks_filtered_by_sprint(self):
        matching_task = Tarea.objects.create(
            codigo="TF-011",
            titulo="Tarea del sprint",
            sprint=self.sprint,
        )
        other_sprint = Sprint.objects.create(
            proyecto=self.project,
            nombre="Otro sprint",
            fecha_inicio=date(2026, 12, 15),
            fecha_fin=date(2026, 12, 28),
        )
        Tarea.objects.create(
            codigo="TF-012",
            titulo="Tarea de otro sprint",
            sprint=other_sprint,
        )

        response = self.client.get(
            "/api/tareas/",
            {"sprint": self.sprint.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["id"] for item in response.json()["results"]],
            [matching_task.id],
        )

    def test_retrieve_task(self):
        tarea = Tarea.objects.create(
            codigo="TF-004",
            titulo="Preparar presentación",
            sprint=self.sprint,
        )

        response = self.client.get(f"/api/tareas/{tarea.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["titulo"], "Preparar presentación")
        self.assertEqual(response.json()["sprint"], self.sprint.id)
        self.assertEqual(response.json()["proyecto_id"], self.project.id)

    def test_task_can_be_moved_between_sprints(self):
        other_sprint = Sprint.objects.create(
            proyecto=self.project,
            nombre="Sprint anterior",
            fecha_inicio=date(2026, 11, 1),
            fecha_fin=date(2026, 11, 14),
        )
        tarea = Tarea.objects.create(
            codigo="TF-009",
            titulo="Tarea existente",
            sprint=other_sprint,
        )
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            f"/api/tareas/{tarea.id}/",
            {"sprint": self.sprint.id},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        tarea.refresh_from_db()
        self.assertEqual(tarea.sprint, self.sprint)
        self.assertEqual(response.json()["proyecto_id"], self.project.id)

    def test_update_task(self):
        tarea = Tarea.objects.create(
            codigo="TF-005",
            titulo="Tarea pendiente",
            sprint=self.sprint,
        )
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            f"/api/tareas/{tarea.id}/",
            {"completada": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        tarea.refresh_from_db()
        self.assertTrue(tarea.completada)

    def test_delete_task(self):
        tarea = Tarea.objects.create(
            codigo="TF-006",
            titulo="Eliminar esta tarea",
            sprint=self.sprint,
        )
        self.client.force_authenticate(self.user)

        response = self.client.delete(f"/api/tareas/{tarea.id}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Tarea.objects.filter(id=tarea.id).exists())

    def test_title_cannot_be_blank(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/tareas/",
            {
                "codigo": "TF-007",
                "titulo": "   ",
                "sprint": self.sprint.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("titulo", response.json())


class ProyectoCrudTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="project-api-user",
            password="TestPassword123!",
        )

    def test_list_projects(self):
        Proyecto.objects.create(nombre="TaskFlow")

        response = self.client.get("/api/proyectos/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["results"][0]["nombre"], "TaskFlow")

    def test_retrieve_project(self):
        project = Proyecto.objects.create(nombre="TaskFlow")

        response = self.client.get(f"/api/proyectos/{project.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["nombre"], "TaskFlow")

    def test_create_project(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/proyectos/",
            {
                "nombre": "TaskFlow",
                "descripcion": "Gestión de tareas",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Proyecto.objects.count(), 1)
        self.assertEqual(response.json()["nombre"], "TaskFlow")

    def test_create_project_requires_authentication(self):
        response = self.client.post(
            "/api/proyectos/",
            {"nombre": "Proyecto protegido"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_update_project(self):
        project = Proyecto.objects.create(nombre="Nombre anterior")
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            f"/api/proyectos/{project.id}/",
            {"nombre": "Nombre actualizado"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.nombre, "Nombre actualizado")

    def test_delete_project(self):
        project = Proyecto.objects.create(nombre="Proyecto temporal")
        self.client.force_authenticate(self.user)

        response = self.client.delete(f"/api/proyectos/{project.id}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Proyecto.objects.filter(id=project.id).exists())

    def test_delete_project_with_sprints_returns_conflict(self):
        project = Proyecto.objects.create(nombre="Proyecto con sprint")
        Sprint.objects.create(
            proyecto=project,
            nombre="Sprint 1",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 14),
        )
        self.client.force_authenticate(self.user)

        response = self.client.delete(f"/api/proyectos/{project.id}/")

        self.assertEqual(response.status_code, 409)
        self.assertTrue(Proyecto.objects.filter(id=project.id).exists())

    def test_project_name_cannot_be_blank(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/proyectos/",
            {"nombre": "   "},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("nombre", response.json())


class SprintCrudTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="sprint-api-user",
            password="TestPassword123!",
        )
        self.project = Proyecto.objects.create(nombre="TaskFlow")

    def create_sprint(self, **overrides):
        values = {
            "proyecto": self.project,
            "nombre": "Sprint 1",
            "fecha_inicio": date(2026, 12, 1),
            "fecha_fin": date(2026, 12, 14),
        }
        values.update(overrides)
        return Sprint.objects.create(**values)

    def test_list_sprints_filtered_by_project(self):
        sprint = self.create_sprint()
        other_project = Proyecto.objects.create(nombre="Otro proyecto")
        Sprint.objects.create(
            proyecto=other_project,
            nombre="Sprint ajeno",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 14),
        )

        response = self.client.get(
            "/api/sprints/",
            {"proyecto": self.project.id},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["id"] for item in response.json()["results"]],
            [sprint.id],
        )

    def test_sprints_can_be_searched_by_project_name(self):
        sprint = self.create_sprint()
        other_project = Proyecto.objects.create(nombre="Otro proyecto")
        Sprint.objects.create(
            proyecto=other_project,
            nombre="Sprint ajeno",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 14),
        )

        response = self.client.get("/api/sprints/", {"search": self.project.nombre})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item["id"] for item in response.json()["results"]],
            [sprint.id],
        )

    def test_retrieve_sprint(self):
        sprint = self.create_sprint()

        response = self.client.get(f"/api/sprints/{sprint.id}/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["proyecto"], self.project.id)

    def test_create_sprint(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/sprints/",
            {
                "proyecto": self.project.id,
                "nombre": "Sprint 2",
                "fecha_inicio": "2026-12-15",
                "fecha_fin": "2026-12-28",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(Sprint.objects.count(), 1)
        self.assertEqual(response.json()["proyecto"], self.project.id)

    def test_create_sprint_requires_authentication(self):
        response = self.client.post(
            "/api/sprints/",
            {
                "proyecto": self.project.id,
                "nombre": "Sprint protegido",
                "fecha_inicio": "2026-12-15",
                "fecha_fin": "2026-12-28",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

    def test_update_sprint(self):
        sprint = self.create_sprint()
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            f"/api/sprints/{sprint.id}/",
            {"nombre": "Sprint actualizado"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        sprint.refresh_from_db()
        self.assertEqual(sprint.nombre, "Sprint actualizado")

    def test_delete_sprint(self):
        sprint = self.create_sprint()
        self.client.force_authenticate(self.user)

        response = self.client.delete(f"/api/sprints/{sprint.id}/")

        self.assertEqual(response.status_code, 204)
        self.assertFalse(Sprint.objects.filter(id=sprint.id).exists())

    def test_delete_sprint_with_tasks_returns_conflict(self):
        sprint = self.create_sprint()
        Tarea.objects.create(
            codigo="TF-010",
            titulo="Tarea protegida",
            sprint=sprint,
        )
        self.client.force_authenticate(self.user)

        response = self.client.delete(f"/api/sprints/{sprint.id}/")

        self.assertEqual(response.status_code, 409)
        self.assertTrue(Sprint.objects.filter(id=sprint.id).exists())

    def test_sprint_dates_are_required(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/sprints/",
            {"proyecto": self.project.id, "nombre": "Sprint incompleto"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("fecha_inicio", response.json())
        self.assertIn("fecha_fin", response.json())

    def test_end_date_cannot_precede_start_date(self):
        self.client.force_authenticate(self.user)

        response = self.client.post(
            "/api/sprints/",
            {
                "proyecto": self.project.id,
                "nombre": "Sprint con fechas invertidas",
                "fecha_inicio": "2026-12-15",
                "fecha_fin": "2026-12-14",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("fecha_fin", response.json())


class TareaEstadoSynchronizationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="task-state-user",
            password="TestPassword123!",
        )
        project = Proyecto.objects.create(nombre="Proyecto de estado")
        self.sprint = Sprint.objects.create(
            proyecto=project,
            nombre="Sprint de estado",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 14),
        )
        self.client.force_authenticate(self.user)

    def test_api_state_updates_completion_flag(self):
        response = self.client.post(
            "/api/tareas/",
            {
                "codigo": "TF-STATE-001",
                "titulo": "Tarea completada",
                "sprint": self.sprint.id,
                "estado": Tarea.Estado.COMPLETADA,
                "completada": False,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        task = Tarea.objects.get(codigo="TF-STATE-001")
        self.assertTrue(task.completada)

    def test_completion_flag_updates_state_for_existing_api_clients(self):
        task = Tarea.objects.create(
            codigo="TF-STATE-002",
            titulo="Tarea pendiente",
            sprint=self.sprint,
        )

        response = self.client.patch(
            f"/api/tareas/{task.pk}/",
            {"completada": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.estado, Tarea.Estado.COMPLETADA)


class WebCrudTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="web-user",
            password="TestPassword123!",
        )
        self.project = Proyecto.objects.create(nombre="Proyecto web")
        self.sprint = Sprint.objects.create(
            proyecto=self.project,
            nombre="Sprint web",
            fecha_inicio=date(2026, 12, 1),
            fecha_fin=date(2026, 12, 14),
        )

    def test_dashboard_loads_its_data_from_the_api(self):
        response = self.client.get(reverse("web:inicio"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "data-api-dashboard")
        self.assertContains(response, "data-dashboard-projects")
        self.assertContains(response, "/static/api/taskflow.js")

    def test_project_list_is_public_and_project_creation_requires_login(self):
        list_response = self.client.get(reverse("web:proyecto_lista"))
        create_response = self.client.get(reverse("web:proyecto_crear"))

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(create_response.status_code, 302)
        self.assertIn(reverse("web:login"), create_response.url)

    def test_lists_details_and_forms_render(self):
        persona = Persona.objects.create(
            nombre="Persona web",
            correo="persona-web@example.com",
        )
        task = Tarea.objects.create(
            codigo="TF-WEB-004",
            titulo="Tarea para navegar",
            sprint=self.sprint,
            responsable=persona,
            autor=persona,
        )
        self.client.force_login(self.user)
        paths = [
            reverse("web:proyecto_lista"),
            reverse("web:proyecto_detalle", kwargs={"pk": self.project.pk}),
            reverse("web:proyecto_crear"),
            reverse("web:proyecto_editar", kwargs={"pk": self.project.pk}),
            reverse("web:proyecto_eliminar", kwargs={"pk": self.project.pk}),
            reverse("web:sprint_lista"),
            reverse("web:sprint_detalle", kwargs={"pk": self.sprint.pk}),
            reverse("web:sprint_crear"),
            reverse("web:sprint_editar", kwargs={"pk": self.sprint.pk}),
            reverse("web:sprint_eliminar", kwargs={"pk": self.sprint.pk}),
            reverse("web:tarea_lista"),
            reverse("web:tarea_detalle", kwargs={"pk": task.pk}),
            reverse("web:tarea_crear"),
            reverse("web:tarea_editar", kwargs={"pk": task.pk}),
            reverse("web:tarea_eliminar", kwargs={"pk": task.pk}),
            reverse("web:persona_lista"),
            reverse("web:persona_detalle", kwargs={"pk": persona.pk}),
            reverse("web:persona_crear"),
            reverse("web:persona_editar", kwargs={"pk": persona.pk}),
            reverse("web:persona_eliminar", kwargs={"pk": persona.pk}),
        ]

        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)

    def test_sprint_form_is_configured_for_api_submission(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "web:sprint_crear_proyecto",
                kwargs={"project_pk": self.project.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-api-resource="sprints"')
        self.assertContains(response, f'data-parent-id="{self.project.pk}"')
        self.assertContains(response, "data-api-fields")

    def test_task_form_exposes_status_and_relation_fields_for_api(self):
        self.client.force_login(self.user)

        response = self.client.get(
            reverse(
                "web:tarea_crear_sprint",
                kwargs={"sprint_pk": self.sprint.pk},
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-api-resource="tareas"')
        self.assertContains(response, f'data-parent-id="{self.sprint.pk}"')
        self.assertContains(response, "data-api-fields")

    def test_anonymous_post_cannot_create_project(self):
        response = self.client.post(
            reverse("web:proyecto_crear"),
            {"nombre": "Proyecto no autorizado", "activo": "on"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertFalse(
            Proyecto.objects.filter(nombre="Proyecto no autorizado").exists()
        )

    def test_authenticated_form_can_submit_to_api_with_session_and_csrf(self):
        client = APIClient(enforce_csrf_checks=True)
        client.force_login(self.user)
        page = client.get(reverse("web:proyecto_crear"))
        csrf_cookie = page.cookies["csrftoken"].value

        response = client.post(
            "/api/proyectos/",
            {"nombre": "Proyecto desde formulario"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_cookie,
        )

        self.assertEqual(response.status_code, 201)
        self.assertTrue(
            Proyecto.objects.filter(nombre="Proyecto desde formulario").exists()
        )

    def test_project_can_be_created_and_updated_from_web(self):
        self.client.force_login(self.user)
        page = self.client.get(reverse("web:proyecto_crear"))
        self.assertContains(page, 'data-api-resource="proyectos"')
        create_response = self.client.post(
            "/api/proyectos/",
            {
                "nombre": "Proyecto creado en web",
                "descripcion": "Descripción del proyecto",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(create_response.status_code, 201)
        project = Proyecto.objects.get(pk=create_response.data["id"])
        update_response = self.client.patch(
            f"/api/proyectos/{project.pk}/",
            {"nombre": "Proyecto web actualizado", "descripcion": "Descripción actualizada"},
            format="json",
        )
        self.assertEqual(update_response.status_code, 200)
        project.refresh_from_db()
        self.assertEqual(project.nombre, "Proyecto web actualizado")

    def test_person_can_be_created_and_updated_from_web(self):
        self.client.force_login(self.user)
        page = self.client.get(reverse("web:persona_crear"))
        self.assertContains(page, 'data-api-resource="personas"')
        create_response = self.client.post(
            "/api/personas/",
            {
                "nombre": "Persona creada en web",
                "correo": "nueva-persona@example.com",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(create_response.status_code, 201)
        person = Persona.objects.get(pk=create_response.data["id"])
        update_response = self.client.patch(
            f"/api/personas/{person.pk}/",
            {"nombre": "Persona actualizada en web"},
            format="json",
        )

        self.assertEqual(update_response.status_code, 200)
        person.refresh_from_db()
        self.assertEqual(person.nombre, "Persona actualizada en web")

    def test_task_can_be_moved_to_another_sprint_from_web(self):
        other_sprint = Sprint.objects.create(
            proyecto=self.project,
            nombre="Otro sprint",
            fecha_inicio=date(2026, 12, 15),
            fecha_fin=date(2026, 12, 28),
        )
        task = Tarea.objects.create(
            codigo="TF-WEB-007",
            titulo="Tarea para mover",
            sprint=self.sprint,
        )
        self.client.force_login(self.user)

        page = self.client.get(reverse("web:tarea_editar", kwargs={"pk": task.pk}))
        self.assertContains(page, 'data-api-resource="tareas"')
        response = self.client.patch(
            f"/api/tareas/{task.pk}/",
            {
                "sprint": other_sprint.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.sprint, other_sprint)
        self.assertFalse(task.completada)

    def test_nested_sprint_creation_assigns_project(self):
        self.client.force_login(self.user)

        page = self.client.get(
            reverse(
                "web:sprint_crear_proyecto",
                kwargs={"project_pk": self.project.pk},
            )
        )
        self.assertContains(page, f'data-parent-id="{self.project.pk}"')
        response = self.client.post(
            "/api/sprints/",
            {
                "proyecto": self.project.pk,
                "nombre": "Sprint creado desde proyecto",
                "fecha_inicio": "2026-12-15",
                "fecha_fin": "2026-12-28",
                "activo": True,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        sprint = Sprint.objects.get(pk=response.data["id"])
        self.assertEqual(sprint.proyecto, self.project)

    def test_nested_task_creation_assigns_sprint_and_syncs_completion(self):
        self.client.force_login(self.user)

        page = self.client.get(
            reverse(
                "web:tarea_crear_sprint",
                kwargs={"sprint_pk": self.sprint.pk},
            )
        )
        self.assertContains(page, f'data-parent-id="{self.sprint.pk}"')
        response = self.client.post(
            "/api/tareas/",
            {
                "codigo": "TF-WEB-003",
                "titulo": "Tarea creada desde sprint",
                "prioridad": Tarea.Prioridad.MEDIA,
                "estado": Tarea.Estado.COMPLETADA,
                "sprint": self.sprint.pk,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        task = Tarea.objects.get(pk=response.data["id"])
        self.assertEqual(task.sprint, self.sprint)
        self.assertTrue(task.completada)

    def test_project_with_sprints_cannot_be_deleted_from_web(self):
        self.client.force_login(self.user)

        page = self.client.get(
            reverse("web:proyecto_eliminar", kwargs={"pk": self.project.pk})
        )
        self.assertContains(page, 'data-api-resource="proyectos"')
        response = self.client.delete(f"/api/proyectos/{self.project.pk}/")

        self.assertEqual(response.status_code, 409)
        self.assertIn("sprints asociados", response.data["detail"])
        self.assertTrue(Proyecto.objects.filter(pk=self.project.pk).exists())

    def test_person_with_tasks_cannot_be_deleted_from_web(self):
        persona = Persona.objects.create(
            nombre="Persona protegida",
            correo="protegida@example.com",
        )
        Tarea.objects.create(
            codigo="TF-WEB-006",
            titulo="Tarea con persona protegida",
            sprint=self.sprint,
            autor=persona,
        )
        self.client.force_login(self.user)

        page = self.client.get(
            reverse("web:persona_eliminar", kwargs={"pk": persona.pk})
        )
        self.assertContains(page, 'data-api-resource="personas"')
        response = self.client.delete(f"/api/personas/{persona.pk}/")

        self.assertEqual(response.status_code, 409)
        self.assertIn("tareas asociadas", response.data["detail"])
        self.assertTrue(Persona.objects.filter(pk=persona.pk).exists())


class HealthEndpointTests(APITestCase):
    def test_health_returns_ok_without_authentication(self):
        response = self.client.get("/api/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "ok")
        self.assertEqual(response.data["database"], "ok")
        self.assertEqual(response.data["migrations"], "ok")
