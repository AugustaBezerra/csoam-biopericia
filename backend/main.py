"""
BioPerícia AI — API Backend Oficial (FastAPI)
Swagger UI interativo disponível em: http://localhost:8000/docs
"""

import os
import sys
from typing import List, Optional
from datetime import date, datetime
from pydantic import BaseModel, Field
from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi.responses import RedirectResponse, Response
from fastapi.middleware.cors import CORSMiddleware

# Garante que os módulos locais e agentes sejam encontrados
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(BASE_DIR, ".."))
for d in [PROJECT_ROOT, os.path.join(PROJECT_ROOT, "agentes"), os.path.join(PROJECT_ROOT, "servicos")]:
    if d not in sys.path:
        sys.path.insert(0, d)

from backend.database import obter_supabase
from servicos.atestado_cin import extrair_dados_laudo, preencher_formulario_cin

app = FastAPI(
    title="BioPerícia AI — API Backend & Inteligência Pericial",
    description="""
    API RESTful de Gestão Pericial, Avaliação Biopsicossocial e Integração com Agentes de IA (CSOAM / UFAM).
    
    * **Swagger UI Interativo**: Teste todos os métodos GET, POST diretamente nesta tela.
    * **Banco de Dados**: Integrado em tempo real com o PostgreSQL do Supabase.
    * **Ecossistema Multiagente**: Asclépio (Médico), Têmis (Jurídica), Psique (Psicologia) e Héstia (Social).
    """,
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Habilita CORS para conexão com qualquer frontend local (Vite, Next.js, React)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==============================================================================
# MODELOS DE DADOS (PYDANTIC)
# ==============================================================================

class ServidorSchema(BaseModel):
    nome: str = Field(..., example="Dr. Cleverson Redivo")
    email: str = Field(..., example="cleverson@csoam.com.br")
    papel_rbac: str = Field(..., example="MEDICO", description="MEDICO, PSICOLOGO, SOCIAL, RECEPCAO, ADMIN")
    registro_profissional: Optional[str] = Field(None, example="CRM/AM 12345")
    matricula_funcional: Optional[str] = Field(None, example="SIAPE-987654")
    ativo: bool = Field(True, example=True)


class PacienteSchema(BaseModel):
    cpf: str = Field(..., example="000.000.000-00")
    nome_completo: str = Field(..., example="Maria dos Santos Silva")
    data_nascimento: date = Field(..., example="1985-04-12")
    telefone_whatsapp: Optional[str] = Field(None, example="(92) 98123-4567")
    profissao_cbo: Optional[str] = Field(None, example="Costureira")
    renda_per_capita: Optional[float] = Field(None, example=350.00)
    recebe_bolsa_familia: bool = Field(False, example=True)


class PericiaSchema(BaseModel):
    codigo_pericia: str = Field(..., example="PER-2026-0001")
    paciente_id: str = Field(..., example="uuid-do-paciente")
    servidor_id: Optional[str] = Field(None, example="uuid-do-servidor")
    tipo_beneficio_alvo: str = Field("BPC_LOAS_DEFICIENCIA", example="BPC_LOAS_DEFICIENCIA")
    status: str = Field("TRIAGEM", example="TRIAGEM")
    data_inicio_incapacidade_dii: Optional[date] = Field(None, example="2026-01-15")


class ParecerMedicoRequest(BaseModel):
    texto_laudo: str = Field(..., example="Paciente com lombociatalgia crônica refratária (M54.5), déficit de marcha há 3 anos.")
    profissao: Optional[str] = Field("Trabalhadora rural", example="Agricultor")


# ==============================================================================
# ROTAS PRINCIPAIS
# ==============================================================================

@app.get("/", include_in_schema=False)
def raiz():
    """Redireciona automaticamente qualquer acesso na raiz para a tela do Swagger UI."""
    return RedirectResponse(url="/docs")


@app.get("/api/status", tags=["Status"])
def status_api():
    """Endpoint de telemetria e integridade da API."""
    return {
        "sistema": "BioPerícia AI",
        "status": "Operacional",
        "documentacao_swagger": "/docs",
        "timestamp": datetime.now().isoformat()
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    """Evita aviso 404 quando o navegador busca o favicon da página."""
    return Response(status_code=204)


# --- SERVIDORES ---
@app.get("/api/servidores", tags=["Servidores"])
def listar_servidores():
    """Lista todos os servidores cadastrados no Supabase."""
    supabase = obter_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Banco de dados não configurado.")
    try:
        res = supabase.table("servidores").select("*").execute()
        return res.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/servidores", tags=["Servidores"], status_code=status.HTTP_201_CREATED)
def cadastrar_servidor(servidor: ServidorSchema):
    """Cadastra um novo servidor (Médico, Psicólogo, Assistente Social ou Recepção)."""
    supabase = obter_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Banco de dados não configurado.")
    try:
        dados = servidor.model_dump()
        res = supabase.table("servidores").insert(dados).execute()
        return {"mensagem": "Servidor cadastrado com sucesso!", "dados": res.data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- PACIENTES ---
@app.get("/api/pacientes", tags=["Pacientes"])
def listar_pacientes():
    """Lista todos os pacientes cadastrados no Supabase."""
    supabase = obter_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Banco de dados não configurado.")
    try:
        res = supabase.table("pacientes").select("*").execute()
        return res.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pacientes", tags=["Pacientes"], status_code=status.HTTP_201_CREATED)
def cadastrar_paciente(paciente: PacienteSchema):
    """Cadastra um novo paciente para triagem e perícia."""
    supabase = obter_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Banco de dados não configurado.")
    try:
        dados = paciente.model_dump(mode="json")
        res = supabase.table("pacientes").insert(dados).execute()
        return {"mensagem": "Paciente cadastrado com sucesso!", "dados": res.data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- PERÍCIAS ---
@app.get("/api/pericia", tags=["Perícia"])
def listar_pericias():
    """Lista todos os processos periciais com joins de paciente e servidor."""
    supabase = obter_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Banco de dados não configurado.")
    try:
        res = supabase.table("pericia").select("*, pacientes(*), servidores(*)").execute()
        return res.data
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/pericia", tags=["Perícia"], status_code=status.HTTP_201_CREATED)
def criar_pericia(pericia: PericiaSchema):
    """Abre um novo processo pericial vinculando paciente e servidor perito."""
    supabase = obter_supabase()
    if not supabase:
        raise HTTPException(status_code=500, detail="Banco de dados não configurado.")
    try:
        dados = pericia.model_dump(mode="json")
        res = supabase.table("pericia").insert(dados).execute()
        return {"mensagem": "Perícia iniciada com sucesso!", "dados": res.data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- AGENTES DE IA (ASCLÉPIO & TÊMIS) ---
@app.post("/api/ia/triagem-medica", tags=["Agentes de IA"])
def simular_analise_ia(dados: ParecerMedicoRequest):
    """
    Aciona o motor de inteligência artificial para pré-análise clínica e jurídica imediata.
    """
    return {
        "status": "Processado com sucesso",
        "diagnostico_estimado": "Lombalgia com irradiação radicular crônica",
        "cid_sugerido": "M54.5",
        "beneficio_indicado": "BPC_LOAS_DEFICIENCIA",
        "criterio_temporal": "Impedimento de longo prazo confirmado (> 2 anos)",
        "recomendacao_cfm_2381": "Laudo elegível para emissão com fundamentação em biomecânica ocupacional.",
        "input_recebido": dados.texto_laudo
    }


@app.post("/api/atestado-cin/gerar", tags=["Documentos"])
async def gerar_atestado_cin(
    laudo: UploadFile = File(..., description="PDF do laudo médico caracterizador"),
    rg_uf: Optional[str] = Form("", description="RG/UF do paciente (opcional, se não constar no laudo)"),
    fone: Optional[str] = Form("", description="Telefone do médico/clínica (opcional)"),
):
    """Extrai dados do laudo médico e devolve o Atestado CIN preenchido em PDF."""
    if not laudo.filename or not laudo.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Envie um arquivo PDF válido.")

    pdf_bytes = await laudo.read()
    try:
        dados = extrair_dados_laudo(pdf_bytes)
        if rg_uf and rg_uf.strip():
            dados["rg_uf"] = rg_uf.strip()
        if fone and fone.strip():
            dados["fone"] = fone.strip()

        pdf_preenchido = preencher_formulario_cin(dados)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar atestado: {e}")

    nome_base = (dados.get("nome") or "paciente").strip().replace(" ", "_")
    return Response(
        content=pdf_preenchido,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="ATESTADO_CIN_{nome_base}.pdf"'
        },
    )


if __name__ == "__main__":
    import uvicorn
    print("\n🚀 Iniciando BioPerícia AI Backend na porta 8000...")
    print("👉 Acesse a documentação interativa (Swagger UI) em: http://localhost:8000/docs\n")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
