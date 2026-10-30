#!/usr/bin/env python3
"""
⚖️ TÊMIS — AGENTE DE INTELIGÊNCIA JURÍDICO-PREVIDENCIÁRIA (CSOAM)
Analisa a documentação clínica (Asclépio) e o histórico de vínculos (CNIS)
para traçar o enquadramento previdenciário ótimo, fundamentação em leis oficiais
(Lei 8.213/91, IN 128/2022, Decreto 3.048/99 e Súmulas da TNU) e blindar o laudo
médico contra armadilhas e indeferimentos sumários do perito do INSS.
"""

import os
import sys
import json
import time
from typing import List, Optional
from pydantic import BaseModel, Field
from google.genai import types

PROJECT_ROOT = os.path.abspath(os.path.dirname(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from hermes_agente import inicializar_cliente_genai, MODELOS_PREFERENCIAIS

CAMINHO_CONHECIMENTO_TEMIS = os.path.join(PROJECT_ROOT, "temis_knowledge.json")


# ---------------------------------------------------------
# Estrutura Pydantic para Saída Jurídico-Previdenciária Rígida
# ---------------------------------------------------------

class ParecerTemisPrevidenciario(BaseModel):
    beneficio_sugerido: str = Field(
        description="Ex: 'B94 — Auxílio-Acidente', 'B31 — Auxílio por Incapacidade Temporária Comum', 'B91 — Incapacidade Acidentária', 'BPC/LOAS (Art. 20 Lei 8.742/93)'"
    )
    beneficio_secundario: Optional[str] = Field(
        default=None,
        description="Benefício alternativo ou fase inicial (ex: B31/B91 durante o repouso agudo, convertendo-se em B94 após a consolidação da sequela)"
    )
    fundamentacao_legal: List[str] = Field(
        description="Artigos de lei, decretos e súmulas aplicáveis com citação exata (ex: 'Art. 86 da Lei 8.213/91', 'Anexo III do Decreto 3.048/99', 'Súmula 47 da TNU')"
    )
    tese_medico_juridica: str = Field(
        description="A 'jogada de informação': orientação estratégica para o Dr. Cleverson redigir o laudo correlacionando a limitação física com o trabalho habitual do paciente"
    )
    armadilhas_do_inss: List[str] = Field(
        description="Onde o perito do INSS costuma negar este tipo de caso e qual o argumento médico-legal para neutralizar essa negativa"
    )
    checklist_documental_obrigatorio: List[str] = Field(
        description="Documentos probatórios essenciais que o paciente precisa levar ao INSS para não ser indeferido no balcão"
    )
    analise_qualidade_segurado_alerta: str = Field(
        description="Parecer sobre o período de graça, necessidade de comprovar desemprego ou enquadramento em isenção de carência"
    )


# ---------------------------------------------------------
# Agente Têmis
# ---------------------------------------------------------

class TemisJuridica:
    """Consultora Jurídico-Previdenciária de Apoio ao Médico Perito."""

    def __init__(self, caminho_conhecimento=CAMINHO_CONHECIMENTO_TEMIS):
        self.caminho_conhecimento = caminho_conhecimento
        self.client = inicializar_cliente_genai()
        self.conhecimento = self._carregar_conhecimento()

    def _carregar_conhecimento(self):
        """Carrega a base oficial de normas, leis e lições aprendidas."""
        if os.path.exists(self.caminho_conhecimento):
            try:
                with open(self.caminho_conhecimento, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception as e:
                print(f"⚠️ [Têmis] Erro ao carregar base de conhecimento: {e}")
        return {}

    def salvar_conhecimento(self):
        """Persiste atualizações na base de conhecimento da Têmis."""
        try:
            with open(self.caminho_conhecimento, "w", encoding="utf-8") as f:
                json.dump(self.conhecimento, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ [Têmis] Erro ao salvar conhecimento: {e}")

    def registrar_licao_aprendida(self, usuario, caso, tese, motivo):
        """Registra novo aprendizado oriundo do Dr. Cleverson ou advogado."""
        registro = {
            "data": time.strftime("%Y-%m-%d %H:%M:%S"),
            "usuario": usuario,
            "caso": caso,
            "tese": tese,
            "motivo": motivo
        }
        self.conhecimento.setdefault("licoes_aprendidas", []).append(registro)
        self.salvar_conhecimento()
        print(f"⚖️ [Têmis] Nova diretriz jurídica aprendida: {caso} -> {tese}")

    def analisar_estrategia_previdenciaria(self, paciente_nome: str, profissao: str, resumo_clinico: str, analise_cnis_dict: dict, cids_identificados: list = None) -> ParecerTemisPrevidenciario:
        """
        Emite o parecer médico-legal estratégico para o caso em análise.
        """
        prompt_sistema = f"""Você é TÊMIS, a Guardiã Jurídico-Previdenciária e Estrategista Legal da Clínica CSOAM (Saúde Ocupacional e Assistência Médica).
Você atua lado a lado com o médico perito (Dr. Cleverson) no mutirão e na clínica, analisando a realidade dos pacientes humildes que frequentemente dão entrada sozinhos no INSS, sem advogado.

SEU OBJETIVO:
Transformar os diagnósticos clínicos e o CNIS em uma tese jurídica impecável, fundamentada nas normas oficiais brasileiras, fornecendo a "jogada de informação" que o médico deve usar no laudo para blindar o benefício contra o perito do INSS.

SUAS FONTES OFICIAIS OBRIGATÓRIAS:
1. Lei Federal nº 8.213/1991 (Planos de Benefícios da Previdência Social - Arts. 15, 19, 20, 26, 42, 59, 86, 118).
2. Decreto Federal nº 3.048/1999 (RPS - Anexo III: Quadro de lesões que dão direito ao Auxílio-Acidente por redução definitiva da capacidade).
3. Instrução Normativa INSS/PRES nº 128/2022 (Regras de carência, período de graça e DII).
4. Lei Federal nº 8.742/1993 (BPC/LOAS Art. 20) e Lei Brasileira de Inclusão (Lei 13.146/2015).
5. Súmula 47 da TNU: Para trabalhadores braçais/humildes, a incapacidade parcial em abstrato torna-se total no concreto devido às condições pessoais e sociais.
6. Súmula 77 da TNU: Seguro-desemprego estende o período de graça por 12 meses adicionais.

DIRETRIZES FUNDAMENTAIS DE ENQUADRAMENTO:
- Se houve trauma/acidente (trabalho, trânsito, moto, doméstico) com perda de segmento anatômico (dedo, falange, artelho), encurtamento, rigidez ou perda de força que reduz a capacidade para a função habitual (ex: pedreiro, motorista, agricultor, servente): O benefício permanente de ouro é o **AUXÍLIO-ACIDENTE (B94)** (Art. 86 da Lei 8.213/91 e Anexo III do Decreto 3.048/99). Este benefício é vitalício, indenizatório e NÃO impede de trabalhar!
- Se a incapacidade for ativa/temporária em fase de recuperação: sugerir B31 ou B91 com prazo estimado em dias (Art. 60, § 8º).
- Se não tiver qualidade de segurado nem carência, mas tiver vulnerabilidade social e impedimento de longo prazo (mínimo 2 anos): sugerir BPC/LOAS (Art. 20, Lei 8.742/93).
- Sempre aponte com clareza as 'armadilhas_do_inss' e os documentos que o paciente precisa levar.
"""

        dados_entrada = {
            "paciente": paciente_nome,
            "profissao_habitual": profissao or "Não especificada / Trabalhador Braçal",
            "resumo_clinico_asclepio": resumo_clinico,
            "analise_cnis": analise_cnis_dict,
            "cids_relevantes": cids_identificados or []
        }

        conteudo_prompt = f"""Analise este caso clínico-pericial da CSOAM e elabore o Parecer Jurídico-Previdenciário Estratégico:

{json.dumps(dados_entrada, ensure_ascii=False, indent=2)}

Emita a saída estritamente no esquema estruturado solicitado. Seja técnico, afiado nas leis federais e estratégico para orientar o médico e a secretária.
"""

        # Executa chamada ao modelo
        for modelo in MODELOS_PREFERENCIAIS:
            try:
                config = types.GenerateContentConfig(
                    system_instruction=prompt_sistema,
                    response_mime_type="application/json",
                    response_schema=ParecerTemisPrevidenciario,
                    temperature=0.1
                )
                resposta = self.client.models.generate_content(
                    model=modelo,
                    contents=[conteudo_prompt],
                    config=config
                )
                if resposta.text:
                    dados = json.loads(resposta.text)
                    return ParecerTemisPrevidenciario(**dados)
            except Exception as e:
                print(f"⚠️ [Têmis] Tentativa com {modelo} falhou: {e}")

        # Fallback de segurança se nenhuma IA responder
        return ParecerTemisPrevidenciario(
            beneficio_sugerido="B31 — Auxílio por Incapacidade Temporária / B94 — Auxílio-Acidente",
            beneficio_secundario=None,
            fundamentacao_legal=[
                "Art. 59 da Lei Federal nº 8.213/1991 (Incapacidade Temporária)",
                "Art. 86 da Lei Federal nº 8.213/1991 (Auxílio-Acidente por Sequela Definitiva)",
                "Anexo III do Decreto nº 3.048/1999"
            ],
            tese_medico_juridica=f"O laudo médico deve correlacionar expressamente a lesão e limitação funcional com a profissão habitual do paciente ({profissao}), indicando se a incapacidade é temporária para reabilitação ou sequela definitiva que reduza a capacidade laboral.",
            armadilhas_do_inss=[
                "Perito da agência pode alegar aptidão laboral caso o laudo não mencione a exigência de esforço físico redobrado ou dor à deambulação/carga",
                "Ausência de comprovação de manutenção da qualidade de segurado na data do evento (DII)"
            ],
            checklist_documental_obrigatorio=[
                "Boletim de atendimento de urgência ou prontuário hospitalar da época do evento",
                "Carteira de Trabalho (CTPS) e Extrato CNIS atualizado",
                "Laudos, radiografias e relatórios médicos atualizados com CRM e CID legíveis"
            ],
            analise_qualidade_segurado_alerta="Verificar competências no CNIS para confirmar vigência do período de graça nos termos do Art. 15 da Lei 8.213/91."
        )


if __name__ == "__main__":
    temis = TemisJuridica()
    print("⚖️ Testando motor de inteligência da Têmis...")
    res = temis.analisar_estrategia_previdenciaria(
        paciente_nome="INGLESSON BRUNO DA SILVA FERREIRA",
        profissao="Motoboy / Entregador",
        resumo_clinico="Vítima de acidente de trânsito em junho/2025 com esmagamento e amputação traumática do 2º pododáctilo do pé esquerdo, limitação de marcha e apoio plantar.",
        analise_cnis_dict={"tem_cnis": False, "status_qualidade_segurado": "Não avaliado por falta de CNIS"}
    )
    print("\n✅ Benefício Sugerido:", res.beneficio_sugerido)
    print("📜 Fundamentação:", res.fundamentacao_legal)
    print("💡 Tese:", res.tese_medico_juridica)
    print("🚫 Armadilhas:", res.armadilhas_do_inss)
    print("📋 Checklist:", res.checklist_documental_obrigatorio)
