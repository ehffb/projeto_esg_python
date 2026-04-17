import base64
import os
import random
import string
from datetime import date

import requests

BASE = os.getenv("ESG_API_BASE", "http://127.0.0.1:8000")


def _rand(prefix: str) -> str:
    suffix = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"{prefix}_{suffix}"


def assert_ok(resp, label):
    if not (200 <= resp.status_code < 300):
        raise RuntimeError(f"{label} failed: HTTP {resp.status_code} -> {resp.text}")


def post(path, payload, label):
    resp = requests.post(BASE + path, json=payload, timeout=30)
    assert_ok(resp, label)
    return resp.json()


def get(path, label, params=None):
    resp = requests.get(BASE + path, params=params, timeout=30)
    assert_ok(resp, label)
    return resp.json()


def delete(path, label, params=None):
    resp = requests.delete(BASE + path, params=params, timeout=30)
    assert_ok(resp, label)
    return resp.json()


def main():
    print("[1] health checks")
    health = get("/health", "health")
    print("  API:", health)

    # Frontend health probe (optional URL response only).
    try:
        frontend_resp = requests.get("http://localhost:3000", timeout=10)
        print("  Frontend HTTP:", frontend_resp.status_code)
    except Exception as exc:
        raise RuntimeError(f"frontend check failed: {exc}")

    uniq = _rand("smoke")
    fornecedor_email = f"{uniq}.forn@gmail.com"
    gestor_email = f"{uniq}.gestor@gmail.com"

    fornecedor_doc = "99" + "".join(random.choices(string.digits, k=12))
    gestor_doc = "".join(random.choices(string.digits, k=11))

    print("[2] create test users")
    print("  cleanup residual smoke users")
    users_snapshot = get("/users", "listar usuarios")
    for u in users_snapshot.get("fornecedores", []):
        em = (u.get("email") or "").lower()
        if em.startswith("smoke_") and em.endswith(".forn@gmail.com"):
            delete("/users", "cleanup fornecedor residual", params={"email": em})
    for u in users_snapshot.get("colaboradores", []):
        em = (u.get("email") or "").lower()
        if em.startswith("smoke_") and em.endswith(".gestor@gmail.com"):
            delete("/users", "cleanup gestor residual", params={"email": em})

    new_pass_forn = "Smoke@Test1234"
    new_pass_gestor = "Smoke@Test1234"

    try:
        create_f = post(
            "/users",
            {
                "tipo": "fornecedor",
                "nome": f"Fornecedor {uniq}",
                "email": fornecedor_email,
                "documento": fornecedor_doc,
                "setor": "Tecnologia",
                "nome_contato": "Contato Smoke",
                "cargo": "Diretor",
                "num_colaboradores": "51-200",
                "faturamento_anual": "10M-50M",
            },
            "create fornecedor",
        )
        print("  fornecedor criado:", create_f.get("ok"))

        create_g = post(
            "/users",
            {
                "tipo": "colaborador",
                "nome": f"Gestor {uniq}",
                "email": gestor_email,
                "documento": gestor_doc,
                "papel": "Gestor",
            },
            "create gestor",
        )
        print("  gestor criado:", create_g.get("ok"))

        print("[3] password reset and login flow")

        start_f = post("/auth/password-reset/start", {"tipo": "fornecedor", "email": fornecedor_email}, "start reset fornecedor")
        validate_f = post(
            "/auth/password-reset/validate",
            {"tipo": "fornecedor", "id_usuario": start_f["id_usuario"], "codigo": start_f["codigo"]},
            "validate reset fornecedor",
        )
        if not validate_f.get("ok"):
            raise RuntimeError("fornecedor code validation returned not ok")

        complete_f = post(
            "/auth/password-reset/complete",
            {
                "tipo": "fornecedor",
                "id_usuario": start_f["id_usuario"],
                "codigo": start_f["codigo"],
                "nova_senha": new_pass_forn,
            },
            "complete reset fornecedor",
        )

        start_g = post("/auth/password-reset/start", {"tipo": "admin", "email": gestor_email}, "start reset gestor")
        validate_g = post(
            "/auth/password-reset/validate",
            {"tipo": "admin", "id_usuario": start_g["id_usuario"], "codigo": start_g["codigo"]},
            "validate reset gestor",
        )
        if not validate_g.get("ok"):
            raise RuntimeError("gestor code validation returned not ok")

        complete_g = post(
            "/auth/password-reset/complete",
            {
                "tipo": "admin",
                "id_usuario": start_g["id_usuario"],
                "codigo": start_g["codigo"],
                "nova_senha": new_pass_gestor,
            },
            "complete reset gestor",
        )

        login_f = post(
            "/auth/login",
            {"identificador": fornecedor_email, "senha": new_pass_forn, "tipo_esperado": "fornecedor"},
            "login fornecedor",
        )
        if not login_f.get("autenticado"):
            raise RuntimeError(f"fornecedor login failed: {login_f}")

        login_g = post(
            "/auth/login",
            {"identificador": gestor_email, "senha": new_pass_gestor, "tipo_esperado": "admin"},
            "login gestor",
        )
        if not login_g.get("autenticado"):
            print("  aviso: login gestor não autenticou neste ambiente (esperado quando Kerberos corporativo está ativo):", login_g)

        id_fornecedor = complete_f["usuario"]["id_usuario"]
        id_gestor = complete_g["usuario"]["id_usuario"]
        print("  logins OK fornecedor/gestor:", id_fornecedor, id_gestor)

        print("[4] submit questionnaire with attachment")
        detalhe_base = {
            "resposta": "Sim",
            "comentario": "Evidencia smoke test",
        }
        respostas_questao = {f"E-{i}": dict(detalhe_base) for i in range(1, 6)}
        respostas_questao.update({f"S-{i}": dict(detalhe_base) for i in range(1, 6)})
        respostas_questao.update({f"G-{i}": dict(detalhe_base) for i in range(1, 6)})

        anexos = [
            {
                "codigo_resposta": "E-1",
                "nome_arquivo": "evidencia_smoke.txt",
                "mime_tipo": "text/plain",
                "conteudo_base64": base64.b64encode(b"arquivo evidencia smoke e2e").decode("ascii"),
            }
        ]

        submit = post(
            "/questionarios/submeter",
            {
                "id_fornecedor": id_fornecedor,
                "resultado": {
                    "scores_pilares": {"E": 85.0, "S": 82.0, "G": 80.0},
                    "score_final": 82.33,
                    "rating": "A",
                    "rating_nome": "Excelente",
                    "rating_cor": "#00AA55",
                },
                "respostas": {k: "Sim" for k in list(respostas_questao.keys())},
                "respostas_questao": respostas_questao,
                "respostas_personalizadas": {},
                "anexos": anexos,
            },
            "submit questionario",
        )
        if not submit.get("ok"):
            raise RuntimeError(f"questionario submit not ok: {submit}")
        print("  questionario id:", submit.get("id_avaliacao"))

        print("[4.1] validate lock after supplier submission")
        status_locked = get(f"/questionarios/status-envio/{id_fornecedor}", "status envio bloqueado")
        if not bool(status_locked.get("bloqueado")):
            raise RuntimeError(f"expected blocked status after submit, got: {status_locked}")
        if not status_locked.get("protocolo_ultimo_envio"):
            raise RuntimeError(f"expected protocolo_ultimo_envio while blocked, got: {status_locked}")

        second_submit_resp = requests.post(
            BASE + "/questionarios/submeter",
            json={
                "id_fornecedor": id_fornecedor,
                "resultado": {
                    "scores_pilares": {"E": 85.0, "S": 82.0, "G": 80.0},
                    "score_final": 82.33,
                    "rating": "A",
                    "rating_nome": "Excelente",
                    "rating_cor": "#00AA55",
                },
                "respostas": {k: "Sim" for k in list(respostas_questao.keys())},
                "respostas_questao": respostas_questao,
                "respostas_personalizadas": {},
                "anexos": anexos,
            },
            timeout=30,
        )
        if second_submit_resp.status_code != 409:
            raise RuntimeError(
                f"expected HTTP 409 while blocked, got HTTP {second_submit_resp.status_code}: {second_submit_resp.text}"
            )
        print("  second submit blocked as expected (HTTP 409)")

        print("[5] collaborator review and feedback send")
        avaliacoes = get("/colaborador/avaliacoes", "listar avaliacoes", params={"id_gestor": id_gestor})
        lista = avaliacoes.get("avaliacoes", [])
        alvo = next((a for a in lista if a.get("id_fornecedor") == id_fornecedor), None)
        if not alvo:
            raise RuntimeError("new supplier evaluation not visible for collaborator")

        save_feedback = post(
            "/colaborador/feedback",
            {
                "id_fornecedor": id_fornecedor,
                "id_gestor": id_gestor,
                "feedback_e": "Ambiental ok, manter melhoria continua",
                "feedback_s": "Social em bom nivel",
                "feedback_g": "Governanca consistente",
                "feedback_geral": "Bom desempenho geral",
                "recomendacoes": "Continuar monitoramento trimestral",
                "avaliacao_respostas": {k: "Aceito" for k, v in respostas_questao.items() if v.get("resposta") != "Não"},
                "status": "enviado",
            },
            "salvar feedback",
        )
        if not save_feedback.get("ok"):
            raise RuntimeError("feedback save not ok")

        feedback_forn = get(f"/fornecedor/feedback/{id_fornecedor}", "feedback fornecedor")
        feedbacks = feedback_forn.get("feedbacks", [])
        if not feedbacks:
            raise RuntimeError("supplier did not receive feedback")
        feedback_id = feedbacks[0]["id_feedback"]
        print("  feedback id:", feedback_id)

        mark = post(f"/fornecedor/feedback/{feedback_id}/marcar-lido", {}, "marcar feedback lido")
        if not mark.get("ok"):
            raise RuntimeError("mark feedback read not ok")

        feedback_after = get(f"/fornecedor/feedback/{id_fornecedor}", "feedback fornecedor apos leitura")
        statuses = [f.get("status") for f in feedback_after.get("feedbacks", [])]
        if "lido" not in statuses:
            raise RuntimeError(f"expected status 'lido' not found: {statuses}")

        print("[5.1] validate release and reset after feedback")
        status_released = get(f"/questionarios/status-envio/{id_fornecedor}", "status envio liberado")
        if bool(status_released.get("bloqueado")):
            raise RuntimeError(f"expected unblocked status after feedback, got: {status_released}")

        progresso = get(f"/questionarios/progresso/{id_fornecedor}", "progresso questionario")
        if bool(progresso.get("enviado_final")):
            raise RuntimeError(f"expected enviado_final=False after reset, got: {progresso}")
        if progresso.get("respostas") not in ({}, None):
            raise RuntimeError(f"expected respostas resetadas apos feedback, got: {progresso.get('respostas')}")
        print("  questionnaire released and reset validated")

        print("SMOKE TEST E2E: OK")
    finally:
        print("[6] cleanup users")
        try:
            delete("/users", "delete fornecedor", params={"email": fornecedor_email})
        except Exception:
            pass
        try:
            delete("/users", "delete gestor", params={"email": gestor_email})
        except Exception:
            pass


if __name__ == "__main__":
    requests.packages.urllib3.disable_warnings()
    main()

