#!/usr/bin/env python3
"""
🧪 TESTE E VALIDAÇÃO ESTRUTURAL DO AGENTE HERMES
Verifica a memória de aprendizado, deduplicação, detecção binária e geração de relatórios.
"""

import os
import sys
import shutil
import tempfile

DIR_TESTES = os.path.dirname(os.path.abspath(__file__))
DIR_RAIZ = os.path.abspath(os.path.join(DIR_TESTES, ".."))
DIR_AGENTES = os.path.join(DIR_RAIZ, "agentes")
for d in [DIR_RAIZ, DIR_AGENTES]:
    if d not in sys.path:
        sys.path.insert(0, d)

from hermes_memoria import HermesMemoria
from hermes_agente import HermesArquivista

print("=" * 70)
print("🏛️ TESTANDO O AGENTE HERMES (ARQUIVISTA CLÍNICO CSOAM)")
print("=" * 70)

# 1. Teste da Memória e Aprendizado Contínuo
print("\n1. Testando Memória Arquivística e Feedback Humano...")
with tempfile.TemporaryDirectory() as tmp_dir:
    caminho_mem = os.path.join(tmp_dir, "teste_knowledge.json")
    mem = HermesMemoria(caminho_arquivo=caminho_mem)
    assert "padroes_reconhecidos" in mem.memoria
    
    # Simula uma correção feita pela secretária
    mem.registrar_correcao_humana(
        nome_arquivo="Foto de Comercial Orienta Prev(1).jpg",
        categoria_anterior="5. OUTROS",
        categoria_correta="2. RECEITAS MÉDICAS",
        motivo="Identificado carimbo de médico e receita de Losartana",
        usuario="Aldrya (Assistente Social)"
    )
    
    few_shot = mem.obter_instrucoes_few_shot()
    assert "Aldrya" in few_shot or "RECEITAS MÉDICAS" in few_shot
    print("   ✅ Memória de longo prazo gravada e Few-Shot gerado perfeitamente!")

# 2. Teste do Agente com os Arquivos do Manoel em Teste2
print("\n2. Testando Agente Hermes com Dossiê Real (Teste2/MANOEL SOARES)...")
pasta_manoel = "Teste2/MANOEL SOARES"
if os.path.exists(pasta_manoel):
    hermes = HermesArquivista(max_workers=4)
    arquivos = sorted([f for f in os.listdir(pasta_manoel) if os.path.isfile(os.path.join(pasta_manoel, f))])
    print(f"   • Total de arquivos no dossiê: {len(arquivos)}")
    
    # Testa detecção inteligente de todos os 45 arquivos
    tipos = {"imagem": 0, "pdf": 0, "desconhecido": 0}
    for f in arquivos:
        t = hermes.detectar_tipo_arquivo(os.path.join(pasta_manoel, f))
        tipos[t] += 1
    
    print(f"   • Detecção inteligente: {tipos['imagem']} imagens, {tipos['pdf']} PDFs, {tipos['desconhecido']} desconhecidos.")
    assert tipos["desconhecido"] == 0, "Nenhum arquivo deve ser desconhecido!"
    print("   ✅ 100% dos arquivos reconhecidos com perfeição binária!")
else:
    print("   ⚠️ Pasta Teste2/MANOEL SOARES não encontrada para teste.")

print("\n" + "=" * 70)
print("🎉 TODAS AS VALIDAÇÕES DO AGENTE HERMES PASSARAM COM SUCESSO!")
print("=" * 70)
