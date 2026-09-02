import pygame
import sys
import math
import json
import os
import threading
import requests
import cv2
import random

# =========================
# CONFIGURAÇÃO DA IA
# =========================
CHAVES_API_GEMINI = [

]

pygame.mixer.pre_init(44100, -16, 2, 512)

pygame.init()

info = pygame.display.Info()
LARGURA = info.current_w
ALTURA = info.current_h
tela = pygame.display.set_mode((LARGURA, ALTURA), pygame.NOFRAME)

# =========================================
# CONFIGURAÇÕES GLOBAIS DE ÁUDIO
# =========================================
musica_ligada = True
efeitos_ligados = True

# =========================================
# SISTEMA DE ÁUDIO E PLAYLIST
# =========================================
pygame.mixer.init()

try:
    som_botao = pygame.mixer.Sound("musicas_SFX/somBotao.wav")
    som_natureza = pygame.mixer.Sound("musicas_SFX/naturezaFundo.mp3")
    som_natureza.set_volume(0.4) # Deixa a natureza mais baixa para não atrapalhar a IA
except:
    som_botao = None
    som_natureza = None

# Playlist de Músicas
playlist = ["musicas_SFX/musica1.mp3", "musicas_SFX/musica2.mp3"]
indice_musica = 0

# Cria um evento customizado para saber quando a música acaba
EVENTO_FIM_MUSICA = pygame.USEREVENT + 1
pygame.mixer.music.set_endevent(EVENTO_FIM_MUSICA)

def tocar_proxima_musica():
    global indice_musica
    try:
        pygame.mixer.music.load(playlist[indice_musica])
        
        # 1. Dá o play obrigatoriamente
        pygame.mixer.music.play() 
        
        # 2. Se a configuração disser que está mudo, congela ela na mesma hora!
        if not musica_ligada:
            pygame.mixer.music.pause()
            
        # Avança para a próxima música
        indice_musica = (indice_musica + 1) % len(playlist)
    except Exception as e:
        print(f"Erro na música: {e}")



# =========================
# SISTEMA DE SALVAMENTO AUTOMÁTICO
# =========================
ARQUIVO_SAVE = "save_zoomind.json"
primeira_vez_area = True 
primeira_vez_catalogo = True 

viu_discurso_final = False

def salvar_jogo():
    global nome_jogador, pontuacao_total, insetos_resolvidos, primeira_vez_area, primeira_vez_catalogo, primeira_vez_wiki, idioma_atual, musica_ligada, efeitos_ligados, viu_discurso_final
    
    dados = {
        "nome_jogador": nome_jogador,
        "pontuacao_total": pontuacao_total,
        "insetos_resolvidos": insetos_resolvidos,
        "primeira_vez_area": primeira_vez_area,
        "primeira_vez_catalogo": primeira_vez_catalogo,
        "primeira_vez_wiki": primeira_vez_wiki,
        "idioma_atual": idioma_atual,
        "musica_ligada": musica_ligada, 
        "efeitos_ligados": efeitos_ligados,
        "viu_discurso_final": viu_discurso_final # <-- NOVO
    }
    try:
        with open(ARQUIVO_SAVE, "w", encoding="utf-8") as f:
            json.dump(dados, f)
    except:
        pass

def carregar_jogo():
    global nome_jogador, pontuacao_total, insetos_resolvidos, primeira_vez_area, primeira_vez_catalogo, idioma_atual, primeira_vez_wiki, musica_ligada, efeitos_ligados, viu_discurso_final
    if os.path.exists(ARQUIVO_SAVE):
        try:
            with open(ARQUIVO_SAVE, "r", encoding="utf-8") as f:
                dados = json.load(f)
                nome_jogador = dados.get("nome_jogador", "")
                pontuacao_total = dados.get("pontuacao_total", 0)
                insetos_resolvidos = dados.get("insetos_resolvidos", [])
                primeira_vez_area = dados.get("primeira_vez_area", True)
                primeira_vez_catalogo = dados.get("primeira_vez_catalogo", True)
                idioma_atual = dados.get("idioma_atual", 0) 
                primeira_vez_wiki = dados.get("primeira_vez_wiki", True)
                musica_ligada = dados.get("musica_ligada", True)
                efeitos_ligados = dados.get("efeitos_ligados", True)
                viu_discurso_final = dados.get("viu_discurso_final", False) # <-- NOVO
        except:
            pass

# =========================================
# PLAYER DE VÍDEO INTEGRADO
# =========================================
def tocar_video(caminho_video, texto_pular_traduzido):
    try:
        cap = cv2.VideoCapture(caminho_video)
        if not cap.isOpened():
            print(f"❌ Não achei o vídeo: {caminho_video}")
            return
            
        fps = cap.get(cv2.CAP_PROP_FPS)
        if fps == 0 or math.isnan(fps): fps = 30 # Proteção caso o vídeo não tenha FPS
        
        clock_video = pygame.time.Clock()
        rodando_video = True
        
        while rodando_video:
            for evento in pygame.event.get():
                if evento.type == pygame.QUIT:
                    cap.release(); pygame.quit(); sys.exit()
                # Se clicar com o mouse ou apertar uma tecla, pula o vídeo!
                if evento.type == pygame.MOUSEBUTTONDOWN or evento.type == pygame.KEYDOWN:
                    rodando_video = False 
                    
            ret, frame = cap.read()
            if not ret:
                break # O vídeo acabou
                
            # Converte as cores do OpenCV para o padrão do Pygame
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame_surf = pygame.image.frombuffer(frame.tobytes(), frame.shape[1::-1], "RGB")
            
            # Estica o vídeo para a tela cheia e desenha
            frame_tela = pygame.transform.smoothscale(frame_surf, (LARGURA, ALTURA))
            tela.blit(frame_tela, (0, 0))
            
            # Botãozinho visual para ensinar a pular o vídeo
            texto_pular = fonte_pequena.render(texto_pular_traduzido, True, (255, 255, 255))
            cx_pular = (LARGURA // 2) - (texto_pular.get_width() // 2)
            desenhar_texto_sombreado(tela, texto_pular_traduzido, fonte_pequena, (255,255,255), cx_pular, 30)
            
            pygame.display.flip()
            clock_video.tick(fps)
            
        cap.release()
    except Exception as e:
        print(f"❌ Erro ao rodar vídeo: {e}")

# --- Variáveis do Novo Tutorial da Wikipédia ---
primeira_vez_wiki = True
dialogos_wiki = [
    "Vejo que você já registrou algumas descobertas incríveis!",
    "Uma dica de ouro: se você clicar na foto de um inseto no Livro...",
    "...vai abrir a página da Enciclopédia dele, com fotos, sons e vídeos reais!",
    "Experimente clicar em algum para ver como é de verdade!"
]
pagina_dialogo_wiki = 0
texto_wiki_atual = ""
indice_letras_wiki = 0
timer_texto_wiki = 0
linha_pronta_wiki = False   

# =========================
# VARIÁVEIS DOS NOVOS DIÁLOGOS
# =========================
dialogos_catalogo = [
    "Este é o seu Livro Ilustrado da Biodiversidade!",
    "Aqui ficam registrados todos os insetos que você já descobriu e acertou no Quiz.",
    "Complete o álbum inteiro para se tornar um verdadeiro Mestre Pesquisador da Amazônia!"
]
pagina_dialogo_catalogo = 0
texto_catalogo_atual = ""
indice_letras_catalogo = 0
timer_texto_catalogo = 0
linha_pronta_catalogo = False
timer_intro_catalogo = 0 # <-- Esse é o cara que vai contar 1 segundo!

# =========================
# VARIÁVEIS DOS NOVOS DIÁLOGOS
# =========================
dialogos_catalogo = [
    "Este é o seu Livro Ilustrado da Biodiversidade!",
    "Aqui ficam registrados todos os insetos que você já descobriu e acertou no Quiz.",
    "Complete o álbum inteiro para se tornar um verdadeiro Mestre Pesquisador da Amazônia!"
]
pagina_dialogo_catalogo = 0
texto_catalogo_atual = ""
indice_letras_catalogo = 0
timer_texto_catalogo = 0
linha_pronta_catalogo = False
timer_intro_catalogo = 0 # <-- Esse é o cara que vai contar 1 segundo!
# =========================
# FUNÇÃO DE CARREGAR ASSETS
# =========================
def carregar_asset(nome, tamanho=None):
    try:
        img = pygame.image.load(f"artes/{nome}").convert_alpha()
        if tamanho:
            return pygame.transform.smoothscale(img, tamanho)
        return img
    except:
        if tamanho:
            surf = pygame.Surface(tamanho, pygame.SRCALPHA)
            surf.fill((255, 0, 255, 100))
            return surf
        return None

# =========================
# CARREGAR IMAGENS PRINCIPAIS
# =========================
personagem_img = carregar_asset("personagem.png", (140, 250)) 
img_botao_ui = carregar_asset("botao2.png") 
img_livro_aberto = carregar_asset("livroAberto.png", (LARGURA, ALTURA)) 
img_menu_fundo = carregar_asset("imgMenu.png", (LARGURA, ALTURA))

img_fundo_matagal = carregar_asset("imgMatagal.png", (LARGURA, ALTURA)) 
# ---> ADICIONE A LINHA DO PÂNTANO AQUI <---
img_fundo_pantano = carregar_asset("imgPantano.png", (LARGURA, ALTURA))

# ATUALIZADO: Usando o arquivo correto do botão de configurações
img_botao_config = carregar_asset("botaoConfig.png", (70, 70)) 

# NOVAS ARTES DO MENU DE CONFIGURAÇÃO
img_config_fundo = carregar_asset("imgConfig.png", (650, 600))
img_seta_dir = carregar_asset("botao3.png", (60, 60))
if img_seta_dir:
    img_seta_esq = pygame.transform.flip(img_seta_dir, True, False) 
else:
    img_seta_esq = None
    
img_som_on = carregar_asset("imgComSom.png", (70, 70))
img_som_off = carregar_asset("imgSemSom.png", (70, 70))

try:
    img_livro_fechado = pygame.image.load("artes/livroFechado.png").convert_alpha()
    img_livro_fechado = pygame.transform.smoothscale(img_livro_fechado, (90, 90)) # Bem maior!
except:
    img_livro_fechado = None

LARGURA_MUNDO = 3840
ALTURA_MUNDO = 2160

try:
    cenario_img = pygame.image.load("artes/cenario.png").convert()
    cenario_img = pygame.transform.smoothscale(cenario_img, (LARGURA_MUNDO, ALTURA_MUNDO))
except:
    cenario_img = pygame.Surface((LARGURA_MUNDO, ALTURA_MUNDO))
    cenario_img.fill((34, 150, 40))

imgs_insetos = {
    "tucandeira": carregar_asset("tucandeira.png", (90, 90)),
    "sauva": carregar_asset("sauva.png", (90, 90)),
    "morphoAzul": carregar_asset("morphoAzul.png", (90, 90)),
    "bichoPau": carregar_asset("bichoPau.png", (90, 90)),
    "louvaDeusFolha": carregar_asset("louvaDeusFolha.png", (90, 90)),
    "gafanhoto": carregar_asset("gafanhoto.png", (90, 90)),
    "besouroAmendoin": carregar_asset("besouroAmendoin.png", (90, 90)),
    "besouroHercules": carregar_asset("besouroHercules.png", (90, 90)),
    "besouroTita": carregar_asset("besouroTita.png", (90, 90)),
    "barataGigante": carregar_asset("barataGigante.png", (90, 90)),
    "percevejo": carregar_asset("percevejo.png", (90, 90)),
    "moscaDaFruta": carregar_asset("moscaDaFruta.png", (90, 90)),
    "cupim": carregar_asset("cupim.png", (90, 90)),
    "borboletaVermelha": carregar_asset("borboletaVermelha.png", (90, 90)),
    "img_thumb_matagal": carregar_asset("thumbMatagal.png", (500, 350)), 
    "img_thumb_pantano": carregar_asset("thumbPantano.png", (500, 350))
}

img_icone_som_wiki = carregar_asset("imgComSom.png", (50, 50))
img_logo = carregar_asset("logoZoomind.png", (700, 350))

pygame.display.set_caption("ZooMind - Interface de Jogo")

icone_app = pygame.image.load("artes/logo.png").convert_alpha() 
pygame.display.set_icon(icone_app)

camera_x = 0
camera_y = 0

COR_SELVA = (34, 150, 40)       
COR_MATAGAL = (40, 100, 40)      
COR_PANTANO = (20, 70, 70)      
COR_UI_FUNDO = (245, 245, 245)
COR_TEXTO = (30, 30, 30)
COR_SOMBRA = (15, 15, 15)       
COR_SILHUETA = (100, 100, 100)
COR_FUNDO_HUD = (30, 30, 30)
COR_BOTAO = (0, 150, 220)
COR_BOTAO_HOVER = (0, 180, 255)

# ==========================================
# CORES E FONTES DO CERTIFICADO VIP
# ==========================================
COR_CERT_GOLD = (220, 170, 45)
COR_CERT_LIGHT_GOLD = (255, 220, 120)
COR_CERT_DARK_GOLD = (145, 95, 15)
COR_CERT_PAPER = (255, 252, 238)
COR_CERT_DARK_GRAY = (65, 65, 65)

fonte_cert_titulo = pygame.font.SysFont("arial", 42, bold=True)
fonte_cert_nome = pygame.font.SysFont("arial", 52, bold=True)
fonte_cert_sub = pygame.font.SysFont("arial", 25, bold=True)
fonte_cert_texto = pygame.font.SysFont("arial", 23)
fonte_cert_inst = pygame.font.SysFont("arial", 21, bold=True)

# Gerador das suas Partículas
particulas_vitoria = []
for _ in range(90):
    particulas_vitoria.append({
        "x": random.randint(0, LARGURA),
        "y": random.randint(0, ALTURA),
        "size": random.randint(1, 4),
        "speed": random.uniform(0.2, 0.8),
        "alpha": random.randint(80, 220),
        "phase": random.uniform(0, math.pi * 2)
    })

fonte_gigante = pygame.font.Font(None, 150)
fonte_titulo = pygame.font.Font(None, 60)
fonte_texto = pygame.font.Font(None, 40)
fonte_pequena = pygame.font.Font(None, 32)

def atualizar_particulas():
    for p in particulas_vitoria:
        p["y"] -= p["speed"]
        if p["y"] < -10:
            p["y"] = ALTURA + 10
            p["x"] = random.randint(0, LARGURA)

def desenhar_texto_central(superficie, texto, fonte, cor, y, shadow=False):
    rendered = fonte.render(texto, True, cor)
    rect = rendered.get_rect(center=(LARGURA // 2, y))
    if shadow:
        shadow_text = fonte.render(texto, True, (0, 0, 0))
        shadow_rect = shadow_text.get_rect(center=(LARGURA // 2 + 2, y + 3))
        superficie.blit(shadow_text, shadow_rect)
    superficie.blit(rendered, rect)

def desenhar_fundo_certificado(superficie, time_value):
    # Seu gradiente verde original
    for y in range(ALTURA):
        ratio = y / ALTURA
        r, g, b = int(8 + ratio * 8), int(55 - ratio * 18), int(25 - ratio * 8)
        pygame.draw.line(superficie, (r, g, b), (0, y), (LARGURA, y))
        
    # Luz ambiente central
    glow = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    pulse = int(25 + math.sin(time_value * 1.5) * 10)
    pygame.draw.circle(glow, (255, 215, 100, pulse), (LARGURA // 2, ALTURA // 2), 420)
    superficie.blit(glow, (0, 0))
    
    # Desenha as partículas
    particle_surface = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
    for p in particulas_vitoria:
        brightness = (math.sin(time_value * 2 + p["phase"]) + 1) / 2
        alpha = int(p["alpha"] * brightness)
        pygame.draw.circle(particle_surface, (255, 215, 80, alpha), (int(p["x"]), int(p["y"])), p["size"])
    superficie.blit(particle_surface, (0, 0))

def desenhar_fundo_escurecido(superficie, area, lista_insetos, imagens):
    # 1. Desenha o cenário atual
    if area.get("fundo"):
        superficie.blit(area["fundo"], (0, 0))
    else:
        superficie.fill(area["cor"])
        
    # 2. Desenha todos os insetos daquela área
    for ins in lista_insetos:
        if ins["area_id"] == area["id"]:
            superficie.blit(imagens[ins["img_key"]], (ins["rect_local"].x, ins["rect_local"].y))
            
    # 3. Aplica a cortina escura por cima de tudo!
    cortina = pygame.Surface((superficie.get_width(), superficie.get_height()), pygame.SRCALPHA)
    cortina.fill((0, 0, 0, 170)) # 170 é a força do escuro (vai de 0 a 255)
    superficie.blit(cortina, (0, 0))

def desenhar_portal_com_nevoa(superficie, rect, img, cor_nevoa):
    camadas = 18
    for i in range(camadas, 0, -1):
        expansao = i * 5 
        rect_nevoa = pygame.Rect(rect.x - expansao, rect.y - expansao, rect.width + expansao*2, rect.height + expansao*2)
        
        surf_temp = pygame.Surface((rect_nevoa.width, rect_nevoa.height), pygame.SRCALPHA)
        # Abaixei o brilho máximo de 60 para 35. Fica bem mais suave e esfumaçado!
        alpha = int(15 * (1 - (i / camadas)))
        
        pygame.draw.rect(surf_temp, (*cor_nevoa, alpha), surf_temp.get_rect(), border_radius=40)
        superficie.blit(surf_temp, (rect_nevoa.x, rect_nevoa.y))
        
    if img:
        superficie.blit(img, (rect.x, rect.y))
        pygame.draw.rect(superficie, (200, 200, 200), rect, width=2)

def desenhar_texto_sombreado(superficie, texto, fonte, cor, x, y):
    sombra = fonte.render(texto, True, COR_SOMBRA)
    superficie.blit(sombra, (x + 4, y + 4)) 
    principal = fonte.render(texto, True, cor)
    superficie.blit(principal, (x, y))

def desenhar_janela(superficie, rect, cor_fundo):
    sombra_rect = pygame.Rect(rect.x + 12, rect.y + 12, rect.width, rect.height)
    pygame.draw.rect(superficie, COR_SOMBRA, sombra_rect)
    pygame.draw.rect(superficie, cor_fundo, rect)
    pygame.draw.rect(superficie, COR_SOMBRA, rect, width=5)

def desenhar_botao(superficie, rect, texto, fonte, posicao_mouse, clicou, ativo=True):
    hovered = rect.collidepoint(posicao_mouse) and ativo
    offset = 3 if hovered else 0 
    
    btn_visual = pygame.Rect(rect.x + offset, rect.y + offset, rect.width, rect.height)
    
    if img_botao_ui and ativo:
        img_redimensionada = pygame.transform.smoothscale(img_botao_ui, (btn_visual.width, btn_visual.height))
        if hovered:
            img_redimensionada.fill((30, 30, 30, 0), special_flags=pygame.BLEND_RGBA_SUB)
        superficie.blit(img_redimensionada, (btn_visual.x, btn_visual.y))
    else:
        sombra_rect = pygame.Rect(rect.x + 6, rect.y + 6, rect.width, rect.height)
        pygame.draw.rect(superficie, COR_SOMBRA, sombra_rect)
        cor = COR_BOTAO_HOVER if hovered else COR_BOTAO
        if not ativo: cor = (100, 100, 100)
        pygame.draw.rect(superficie, cor, btn_visual)
        pygame.draw.rect(superficie, (255, 255, 255), btn_visual, width=3) 
        pygame.draw.rect(superficie, COR_SOMBRA, btn_visual, width=4)      
    
    palavras = str(texto).split(' ')
    linhas = []
    linha_atual = ""
    for palavra in palavras:
        teste_linha = linha_atual + palavra + " "
        if fonte.size(teste_linha)[0] < btn_visual.width - 20:
            linha_atual = teste_linha
        else:
            if linha_atual:
                linhas.append(linha_atual.strip())
            linha_atual = palavra + " "
    if linha_atual:
        linhas.append(linha_atual.strip())
        
    altura_total = len(linhas) * fonte.get_linesize()
    cy = btn_visual.y + (btn_visual.height // 2) - (altura_total // 2)
    
    for linha in linhas:
        texto_render = fonte.render(linha, True, (255, 255, 255))
        cx = btn_visual.x + (btn_visual.width // 2) - (texto_render.get_width() // 2)
        sombra_txt = fonte.render(linha, True, (0, 0, 0))
        superficie.blit(sombra_txt, (cx + 2, cy + 2))
        superficie.blit(texto_render, (cx, cy))
        cy += fonte.get_linesize()
    
    resultado = hovered and clicou
    if resultado and efeitos_ligados and som_botao:
        som_botao.play() # O som morre automaticamente aos 300ms!
    return resultado

# Função para Botões Físicos sem fundo (Apenas Imagem)
def desenhar_botao_imagem(superficie, img, rect, posicao_mouse, clicou):
    hovered = rect.collidepoint(posicao_mouse)
    offset = 3 if hovered else 0 
    
    if img:
        superficie.blit(img, (rect.x + offset, rect.y + offset))
    else:
        pygame.draw.rect(superficie, (255, 0, 0), rect)
        
    resultado = hovered and clicou
    if resultado and efeitos_ligados and som_botao:
        som_botao.play() 
        
    return resultado

# =========================
# BANCO DE DADOS OFFLINE DOS INSETOS
# =========================
insetos = [
    {
        "id": 1, "area_id": "matagal", "img_key": "tucandeira", "pontos": 15, "resposta_correta": 0,
        "nome": "Formiga Tucandeira", 
        "nome_es": "Hormiga Bala",
        "info": ["A picada dessa formiga dói tanto que parece um tiro! Por isso, algumas tribos indígenas a usam em um teste de coragem."], 
        "info_es": ["¡La picadura de esta hormiga duele tanto que parece un disparo! Por eso, algunas tribus indígenas la usan en una prueba de valor."],
        "pergunta": "Por que os jovens guerreiros de algumas tribos vestem luvas cheias de formigas-tucandeiras?", 
        "pergunta_es": "¿Por qué los jóvenes guerreros de algunas tribus usan guantes llenos de hormigas tucandeiras?",
        "opcoes": ["A) Para provar que são fortes e corajosos e virarem adultos.", "B) Para pintar as mãos com a tinta que a formiga solta.", "C) Para usar o veneno como remédio contra febre."], 
        "opcoes_es": ["A) Para demostrar que son fuertes y valientes y convertirse en adultos.", "B) Para pintarse las manos con la tinta que suelta la hormiga.", "C) Para usar el veneno como remedio contra la fiebre."],
        "explicacao": "A ideia do teste é aguentar a dor sem chorar! Isso mostra para a tribo que o jovem já é forte o suficiente para ser considerado um guerreiro adulto.",
        "explicacao_es": "¡La idea de la prueba es soportar el dolor sin llorar! Esto le demuestra a la tribu que el joven ya es lo suficientemente fuerte para ser considerado un guerrero adulto."
    },
    {
        "id": 2, "area_id": "matagal", "img_key": "sauva", "pontos": 15, "resposta_correta": 1,
        "nome": "Saúva", 
        "nome_es": "Hormiga Cortadora",
        "info": ["As saúvas cortam milhares de folhas e levam para o formigueiro, mas elas não comem essas folhas!"], 
        "info_es": ["¡Las hormigas cortadoras llevan miles de hojas a su hormiguero, pero en realidad no comen esas hojas!"],
        "pergunta": "Se as saúvas não comem as folhas, o que elas fazem com elas lá embaixo da terra?", 
        "pergunta_es": "Si las hormigas cortadoras no comen las hojas, ¿qué hacen con ellas bajo tierra?",
        "opcoes": ["A) Usam as folhas como cobertores para o inverno.", "B) Elas amassam as folhas para cultivar uma 'horta' de fungos, que é a comida delas.", "C) Elas forram as paredes do formigueiro para não entrar água."], 
        "opcoes_es": ["A) Usan las hojas como cobijas para el invierno.", "B) Trituran las hojas para cultivar un 'huerto' de hongos, que es su verdadera comida.", "C) Forran las paredes del hormiguero para que no entre el agua."],
        "explicacao": "Elas são fazendeiras da natureza! Elas usam as folhas para plantar cogumelos (fungos) minúsculos. É desse fungo que o formigueiro inteiro se alimenta.",
        "explicacao_es": "¡Son las granjeras de la naturaleza! Usan las hojas para plantar hongos minúsculos. De este hongo se alimenta todo el hormiguero."
    },
    {
        "id": 3, "area_id": "matagal", "img_key": "morphoAzul", "pontos": 25, "resposta_correta": 0,
        "nome": "Borboleta-azul", 
        "nome_es": "Mariposa Morpho Azul",
        "info": ["Acredite se quiser: a asa dessa borboleta não tem tinta nem pigmento azul! A cor vem de um truque de luz."], 
        "info_es": ["Aunque no lo creas: ¡el ala de esta mariposa no tiene tinta ni pigmento azul! El color proviene de un truco de luz."],
        "pergunta": "Como a asa da borboleta consegue brilhar num azul tão forte sem ter nenhuma 'tinta' azul?", 
        "pergunta_es": "¿Cómo logra el ala de la mariposa brillar en un azul tan fuerte sin tener ninguna 'tinta' azul?",
        "opcoes": ["A) Ela tem escamas minúsculas que funcionam como espelhos e refletem a luz do sol na cor azul.", "B) Ela suga a cor azul da água dos rios da Amazônia.", "C) Ela solta um pó mágico que brilha no escuro."], 
        "opcoes_es": ["A) Tiene escamas minúsculas que funcionan como espejos y reflejan la luz del sol en color azul.", "B) Succiona el color azul del agua de los ríos de la Amazonía.", "C) Suelta un polvo mágico que brilla en la oscuridad."],
        "explicacao": "É uma ilusão de ótica da natureza! As asinhas dela têm ranhuras tão pequenininhas que, quando a luz do sol bate, elas rebatem apenas a luz azul direto para os nossos olhos.",
        "explicacao_es": "¡Es una ilusión óptica de la naturaleza! Sus alitas tienen ranuras tan pequeñas que, cuando la luz del sol las golpea, rebotan solo la luz azul directo a nuestros ojos."
    },
    {
        "id": 4, "area_id": "matagal", "img_key": "bichoPau", "pontos": 20, "resposta_correta": 1,
        "nome": "Bicho-pau", 
        "nome_es": "Insecto Palo",
        "info": ["Além de parecer um graveto de verdade, a fêmea do bicho-pau tem um 'superpoder' muito curioso para salvar a espécie."], 
        "info_es": ["Además de parecer una ramita de verdad, la hembra del insecto palo tiene un 'superpoder' muy curioso para salvar la especie."],
        "pergunta": "O que as fêmeas do bicho-pau conseguem fazer quando não há nenhum macho por perto?", 
        "pergunta_es": "¿Qué logran hacer las hembras del insecto palo cuando no hay ningún macho cerca?",
        "opcoes": ["A) Elas se transformam em machos durante a noite.", "B) Elas conseguem botar ovos que viram clones perfeitos delas mesmas.", "C) Elas emitem um som que chama machos que estão a quilômetros de distância."], 
        "opcoes_es": ["A) Se transforman en machos durante la noche.", "B) Logran poner huevos que se convierten en clones perfectos de ellas mismas.", "C) Emiten un sonido que llama a machos que están a kilómetros de distancia."],
        "explicacao": "Se a fêmea não encontrar um namorado, ela não deixa a espécie acabar: ela bota ovos sozinha e de lá saem várias filhinhas iguaizinhas a ela! O nome chique disso é partenogênese.",
        "explicacao_es": "Si la hembra no encuentra pareja, no deja que la especie se acabe: ¡pone huevos sola y de allí salen varias hijitas igualitas a ella! El nombre científico de esto es partenogénesis."
    },
    {
        "id": 5, "area_id": "matagal", "img_key": "louvaDeusFolha", "pontos": 30, "resposta_correta": 0,
        "nome": "Louva-a-deus-folha", 
        "nome_es": "Mantis Hoja",
        "info": ["O louva-a-deus é um caçador ninja! Ele tem uma visão 3D parecida com a nossa, sendo um dos únicos insetos com esse talento."], 
        "info_es": ["¡La mantis es un cazador ninja! Tiene una visión 3D parecida a la nuestra, siendo uno de los pocos insectos con este talento."],
        "pergunta": "Por que enxergar em 3D é tão importante para o louva-a-deus na hora da caça?", 
        "pergunta_es": "¿Por qué ver en 3D es tan importante para la mantis a la hora de cazar?",
        "opcoes": ["A) Ajuda a calcular a distância certinha para ele não errar o bote na presa.", "B) Permite que ele veja através das folhas para achar insetos escondidos.", "C) Faz com que as cores das flores fiquem mais fortes e fáceis de achar."], 
        "opcoes_es": ["A) Le ayuda a calcular la distancia exacta para no fallar el ataque a su presa.", "B) Le permite ver a través de las hojas para encontrar insectos escondidos.", "C) Hace que los colores de las flores se vean más fuertes y fáciles de encontrar."],
        "explicacao": "Como ele precisa dar um bote muito rápido usando as garras da frente, a visão 3D funciona como uma régua de precisão! Ele sabe exatamente a quantos centímetros o outro inseto está.",
        "explicacao_es": "Como necesita dar un golpe muy rápido usando sus garras delanteras, ¡la visión 3D funciona como una regla de precisión! Sabe exactamente a cuántos centímetros está el otro insecto."
    },
    {
        "id": 6, "area_id": "matagal", "img_key": "gafanhoto", "pontos": 10, "resposta_correta": 2,
        "nome": "Gafanhoto-gigante", 
        "nome_es": "Saltamontes Gigante",
        "info": ["Os gafanhotos são campeões de salto em distância! E o segredo deles está nos 'joelhos', que funcionam como catapultas."], 
        "info_es": ["¡Los saltamontes son campeones de salto de longitud! Y su secreto está en sus 'rodillas', que funcionan como catapultas."],
        "pergunta": "Qual é a peça secreta dentro da perna do gafanhoto que faz ele pular tão longe?", 
        "pergunta_es": "¿Cuál es la pieza secreta dentro de la pata del saltamontes que lo hace saltar tan lejos?",
        "opcoes": ["A) Eles têm pequenos bolsões de ar que explodem como foguetes.", "B) Eles têm um líquido super escorregadio que os faz deslizar no ar.", "C) Eles têm uma mola natural super elástica escondida nas articulações."], 
        "opcoes_es": ["A) Tienen pequeños bolsillos de aire que explotan como cohetes.", "B) Tienen un líquido súper resbaladizo que los hace deslizarse por el aire.", "C) Tienen un resorte natural súper elástico escondido en las articulaciones."],
        "explicacao": "Essa 'mola' natural é feita de uma proteína especial. Quando ele dobra a perna, a mola encolhe. Quando ele solta, a mola empurra o corpo dele com uma força absurda para cima!",
        "explicacao_es": "Este 'resorte' natural está hecho de una proteína especial. Cuando dobla la pata, el resorte se encoge. ¡Cuando la suelta, el resorte empuja su cuerpo hacia arriba con una fuerza absurda!"
    },
    {
        "id": 7, "area_id": "matagal", "img_key": "besouroAmendoin", "pontos": 20, "resposta_correta": 1,
        "nome": "Jequitiranaboia", 
        "nome_es": "Machaca",
        "info": ["Esse besouro tem uma cabeça enorme e oca que lembra um amendoim, e a pintura das asas dele parece ter dois olhos gigantes."], 
        "info_es": ["Este insecto tiene una cabeza enorme y hueca que parece un maní, y el dibujo de sus alas parece tener dos ojos gigantes."],
        "pergunta": "Para que serve essa 'fantasia' de cabeça torta e olhos falsos nas asas?", 
        "pergunta_es": "¿Para qué sirve este 'disfraz' de cabeza extraña y ojos falsos en las alas?",
        "opcoes": ["A) Para enxergar melhor os inimigos durante a noite.", "B) Para assustar os macacos e pássaros, fingindo ser a cabeça de um animal maior.", "C) Para guardar água da chuva dentro da cabeça oca."], 
        "opcoes_es": ["A) Para ver mejor a los enemigos durante la noche.", "B) Para asustar a los monos y pájaros, fingiendo ser la cabeza de un animal más grande.", "C) Para guardar agua de lluvia dentro de la cabeza hueca."],
        "explicacao": "Um passarinho que ia comer o besouro toma um susto quando vê aqueles olhos falsos encarando ele, acha que é um monstro maior e foge voando. Os cientistas chamam isso de mimetismo.",
        "explicacao_es": "Un pajarito que iba a comerse al insecto se asusta cuando ve esos ojos falsos mirándolo, piensa que es un monstruo más grande y sale volando. Los científicos llaman a esto mimetismo."
    },
    {
        "id": 8, "area_id": "pantano", "img_key": "besouroHercules", "pontos": 40, "resposta_correta": 0,
        "nome": "Besouro-hércules", 
        "nome_es": "Escarabajo Hércules",
        "info": ["Antes de virar um besouro fortão, ele passa anos sendo uma larva gigante e gordinha que adora comer madeira podre."], 
        "info_es": ["Antes de convertirse en un escarabajo muy fuerte, pasa años siendo una larva gigante y gordita a la que le encanta comer madera podrida."],
        "pergunta": "Por que essas larvas comilonas são as grandes 'heroínas' da natureza?", 
        "pergunta_es": "¿Por qué estas larvas comelonas son las grandes 'heroínas' de la naturaleza?",
        "opcoes": ["A) Porque elas comem troncos caídos, transformando o lixo da floresta em adubo bom para o solo.", "B) Porque elas comem ervas daninhas que matam as árvores.", "C) Porque elas cavam túneis que viram esconderijos para formigas."], 
        "opcoes_es": ["A) Porque comen troncos caídos, transformando la basura de la selva en un buen abono para el suelo.", "B) Porque comen malas hierbas que matan a los árboles.", "C) Porque cavan túneles que se convierten en escondites para las hormigas."],
        "explicacao": "Elas são a equipe de reciclagem da floresta! Sem elas, a mata ficaria cheia de árvores mortas. Elas trituram a madeira velha e o cocô delas serve de vitamina para as árvores novas crescerem.",
        "explicacao_es": "¡Son el equipo de reciclaje de la selva! Sin ellas, el bosque estaría lleno de árboles muertos. Trituran la madera vieja y su popó sirve de vitamina para que crezcan árboles nuevos."
    },
    {
        "id": 9, "area_id": "pantano", "img_key": "besouroTita", "pontos": 45, "resposta_correta": 0,
        "nome": "Besouro-titã", 
        "nome_es": "Escarabajo Titán",
        "info": ["O besouro-titã é um gigante que consegue quebrar um lápis no meio com a mandíbula! Mas o mais bizarro é que o adulto nunca come nada."], 
        "info_es": ["¡El escarabajo titán es un gigante que puede romper un lápiz por la mitad con su mandíbula! Pero lo más raro es que el adulto nunca come nada."],
        "pergunta": "Se o besouro-titã adulto não come, como ele tem força para andar, voar e procurar uma namorada?", 
        "pergunta_es": "Si el escarabajo titán adulto no come, ¿cómo tiene fuerza para caminar, volar y buscar pareja?",
        "opcoes": ["A) Ele usa a gordura e energia que ele guardou durante todos os anos em que era uma larva.", "B) Ele absorve a energia do sol igual a uma planta.", "C) Ele bebe a seiva que escorre das folhas grandes."], 
        "opcoes_es": ["A) Usa la grasa y energía que guardó durante todos los años en que fue una larva.", "B) Absorbe la energía del sol igual que una planta.", "C) Bebe la savia que gotea de las hojas grandes."],
        "explicacao": "A vida de adulto dele dura pouquíssimo tempo! Como o único objetivo dele é arrumar uma namorada, ele não perde tempo comendo. Ele usa só o 'tanque de reserva' da época de bebê.",
        "explicacao_es": "¡Su vida de adulto dura poquísimo tiempo! Como su único objetivo es encontrar pareja, no pierde tiempo comiendo. Usa solo el 'tanque de reserva' de cuando era un bebé."
    },
    {
        "id": 10, "area_id": "pantano", "img_key": "barataGigante", "pontos": 15, "resposta_correta": 1,
        "nome": "Barata-gigante", 
        "nome_es": "Cucaracha Gigante",
        "info": ["Essa barata gigante vive no chão da floresta e não gosta de briga. Se um bicho tenta atacá-la, ela tenta espantá-lo fazendo um barulho assustador."], 
        "info_es": ["Esta cucaracha gigante vive en el suelo del bosque y no le gustan las peleas. Si un animal intenta atacarla, trata de espantarlo haciendo un ruido aterrador."],
        "pergunta": "Qual é o truque bizarro que ela usa para fazer barulho e espantar os inimigos?", 
        "pergunta_es": "¿Cuál es el truco extraño que usa para hacer ruido y espantar a sus enemigos?",
        "opcoes": ["A) Ela bate a cabeça em pedras ocas para fazer eco.", "B) Ela espreme o ar para fora da carapaça, fazendo um 'chiado' que parece uma cobra brava.", "C) Ela esfrega as pernas de trás muito rápido, como um grilo gigante."], 
        "opcoes_es": ["A) Golpea su cabeza contra piedras huecas para hacer eco.", "B) Expulsa el aire de su caparazón, haciendo un 'silbido' que suena como una serpiente furiosa.", "C) Frota sus patas traseras muy rápido, como un grillo gigante."],
        "explicacao": "Diferente de outros insetos, ela emite o som respirando forte! Ela assopra o ar com força por uns furinhos na barriga e faz um chiado (sibilo) tão alto que o predador se assusta achando que é uma serpente.",
        "explicacao_es": "A diferencia de otros insectos, ¡emite el sonido respirando fuerte! Sopla el aire con fuerza por unos agujeritos en su barriga y hace un silbido tan fuerte que el depredador se asusta pensando que es una serpiente."
    },
    {
        "id": 11, "area_id": "pantano", "img_key": "percevejo", "pontos": 15, "resposta_correta": 1,
        "nome": "Percevejo-assassino", 
        "nome_es": "Chinche Asesina",
        "info": ["Você já deve ter ouvido falar na 'bomba de fedor' do percevejo. Se você mexer com ele, ele solta um líquido com um cheiro terrível."], 
        "info_es": ["Seguro has oído hablar de la 'bomba apestosa' del chinche. Si lo molestas, suelta un líquido con un olor terrible."],
        "pergunta": "Além de ser muito fedido, o que mais esse líquido faz para afastar quem quer devorá-lo?", 
        "pergunta_es": "Además de ser muy apestoso, ¿qué más hace este líquido para alejar a quienes quieren devorarlo?",
        "opcoes": ["A) Ele gruda nas patas do predador como uma supercola.", "B) Ele arde muito, machucando a boca e o nariz de quem tenta dar a mordida.", "C) Ele faz o percevejo mudar de cor e ficar camuflado na hora."], 
        "opcoes_es": ["A) Se pega a las patas del depredador como un súper pegamento.", "B) Arde mucho, lastimando la boca y la nariz de quien intenta morderlo.", "C) Hace que el chinche cambie de color y se camufle al instante."],
        "explicacao": "O líquido não é só perfume ruim, é uma defesa ácida! Tem um gosto tão horrível e ardido que o pássaro ou lagarto é obrigado a cuspir o inseto fora bem rápido.",
        "explicacao_es": "El líquido no es solo un mal perfume, ¡es una defensa ácida! Tiene un sabor tan horrible y ardiente que el pájaro o lagarto se ve obligado a escupir el insecto muy rápido."
    },
    {
        "id": 12, "area_id": "pantano", "img_key": "moscaDaFruta", "pontos": 25, "resposta_correta": 0,
        "nome": "Mosca-da-fruta", 
        "nome_es": "Mosca de la fruta",
        "info": ["Acredite: nós temos muito em comum com a pequena mosquinha que voa nas bananas maduras. O corpo e o DNA dela funcionam de um jeito bem parecido com o nosso!"], 
        "info_es": ["Créelo: tenemos mucho en común con la pequeña mosca que vuela sobre los plátanos maduros. ¡Su cuerpo y su ADN funcionan de una manera muy parecida a la nuestra!"],
        "pergunta": "Como essa semelhança com a gente ajuda os cientistas nos laboratórios do mundo todo?", 
        "pergunta_es": "¿Cómo ayuda esta similitud con nosotros a los científicos en los laboratorios de todo el mundo?",
        "opcoes": ["A) Os cientistas estudam as moscas para entender e criar remédios para doenças dos humanos.", "B) Os cientistas usam as asas da mosca para criar roupas mais resistentes.", "C) As moscas ajudam os cientistas a prever a chuva na floresta."], 
        "opcoes_es": ["A) Los científicos estudian a las moscas para entender y crear medicinas para enfermedades humanas.", "B) Los científicos usan las alas de la mosca para crear ropa más resistente.", "C) Las moscas ayudan a los científicos a predecir la lluvia en la selva."],
        "explicacao": "Como a mosca tem filhotes super rápido (em poucos dias), os pesquisadores testam vitaminas e remédios nelas e conseguem ver se funciona bem rapidinho para depois usar em humanos!",
        "explicacao_es": "Como la mosca tiene crías súper rápido (en pocos días), los investigadores prueban vitaminas y medicinas en ellas y pueden ver rápidamente si funcionan para luego usarlas en humanos."
    },
    {
        "id": 13, "area_id": "pantano", "img_key": "cupim", "pontos": 20, "resposta_correta": 2,
        "nome": "Cupim", 
        "nome_es": "Termita",
        "info": ["Os cupinzeiros são castelos enormes de barro. Dentro deles, moram milhões de cupins bem apertados, o que daria muito calor, mas a casa deles é super fresca!"], 
        "info_es": ["Los termiteros son enormes castillos de barro. Dentro viven millones de termitas muy apretadas, lo que daría mucho calor, ¡pero su casa es súper fresca!"],
        "pergunta": "Como os cupins constroem suas casas para não morrerem cozinhados de calor lá dentro?", 
        "pergunta_es": "¿Cómo construyen las termitas sus casas para no morir cocinadas de calor allí dentro?",
        "opcoes": ["A) Eles deixam poças de água da chuva no chão para funcionar como piscina.", "B) Eles fazem buracos só do lado que não bate sol.", "C) Eles fazem túneis que funcionam como chaminés, o ar quente sai por cima e o ar fresco entra por baixo."], 
        "opcoes_es": ["A) Dejan charcos de agua de lluvia en el suelo para que funcionen como piscina.", "B) Hacen agujeros solo en el lado donde no da el sol.", "C) Hacen túneles que funcionan como chimeneas, el aire caliente sale por arriba y el aire fresco entra por abajo."],
        "explicacao": "Eles criam um sistema de ar-condicionado de barro natural. O ar quente sobe e sai pelas torres do cupinzeiro, puxando uma brisa fresca lá do solo. Genial, né?",
        "explicacao_es": "Crean un sistema de aire acondicionado de barro natural. El aire caliente sube y sale por las torres del termitero, atrayendo una brisa fresca desde el suelo. ¡Genial, verdad?"
    },
    {
        "id": 14, "area_id": "pantano", "img_key": "borboletaVermelha", "pontos": 20, "resposta_correta": 0,
        "nome": "Borboleta-castanha", 
        "nome_es": "Mariposa Cartero",
        "info": ["Enquanto muitos bichos se escondem na cor das folhas, essas borboletas fazem o contrário: elas voam se exibindo num vermelhão super chamativo."], 
        "info_es": ["Mientras que muchos animales se esconden en el color de las hojas, estas mariposas hacen lo contrario: vuelan luciendo un rojo súper llamativo."],
        "pergunta": "Por que exibir uma cor tão viva não é um perigo, mas sim algo que salva a vida dessa borboleta?", 
        "pergunta_es": "¿Por qué mostrar un color tan vivo no es un peligro, sino algo que salva la vida de esta mariposa?",
        "opcoes": ["A) A cor forte funciona como uma placa de aviso dizendo: 'Eu sou venenosa, nem tente me comer!'.", "B) Ela cega os pássaros temporariamente com o reflexo do sol na asa.", "C) A cor atrai formigas que viram os guarda-costas dela."], 
        "opcoes_es": ["A) El color fuerte funciona como un cartel de advertencia que dice: '¡Soy venenosa, ni intentes comerme!'.", "B) Ciega temporalmente a los pájaros con el reflejo del sol en su ala.", "C) El color atrae a las hormigas que se convierten en sus guardaespaldas."],
        "explicacao": "Na natureza, usar vermelho, amarelo e laranja bem fortes significa: PERIGO! É um jeito de avisar pros passarinhos que ela comeu plantas tóxicas e vai fazer mal pra barriga deles.",
        "explicacao_es": "En la naturaleza, usar rojo, amarillo y naranja muy fuertes significa: ¡PELIGRO! Es una forma de avisar a los pajaritos que comió plantas tóxicas y les hará doler la barriga."
    }
]

# =========================================
# DADOS EXTRAS DA WIKIPÉDIA (Fotos, Vídeos e Sons)
# =========================================
dados_wiki = {
    1: {"cientifico": "Paraponera clavata", "foto": "tucandeiraReal.jpg", "som": "tucandeiraAudio.wav", "video": "tucandeiraVideo.mp4"},
    2: {"cientifico": "Atta spp.", "foto": "sauvaReal.jpg", "som": None, "video": "sauvaVideo.mp4"},
    3: {"cientifico": "Morpho menelaus", "foto": "morphoAzulReal.jpg", "som": None, "video": "morphoAzulVideo.mp4"},
    4: {"cientifico": "Phasmatodea", "foto": "bichoPauReal.jpg", "som": None, "video": "bichoPauVideo.mp4"},
    5: {"cientifico": "Phylliidae", "foto": "louvaDeusFolhaReal.jpg", "som": None, "video": "louvaDeusFolhaVideo.mp4"},
    6: {"cientifico": "Tropidacris cristata", "foto": "gafanhotoReal.jpg", "som": "gafanhotoAudio.wav", "video": "gafanhotoGiganteVideo.mp4"},
    7: {"cientifico": "Fulgora laternaria", "foto": "besouroAmendoinReal.jpg", "som": None, "video": "besouroAmendoinVideo.mp4"},
    8: {"cientifico": "Dynastes hercules", "foto": "besouroHerculesReal.jpg", "som": "besouroHerculesAudio.wav", "video": "besouroHerculesVideo.mp4"},
    9: {"cientifico": "Titanus giganteus", "foto": "besouroTitaReal.jpg", "som": "besouroTitaAudio.wav", "video": "besouroTitaVideo.mp4"},
    10: {"cientifico": "Gromphadorhina portentosa", "foto": "barataGiganteReal.jpg", "som": "barataAudio.wav", "video": "barataGiganteVideo.mp4"},
    11: {"cientifico": "Reduviidae", "foto": "percevejoAssassinoReal.jpg", "som": None, "video": "percevejoAssassinoVideo.mp4"},
    12: {"cientifico": "Drosophila melanogaster", "foto": "moscaDaFrutaReal.jpg", "som": "moscaDaFrutaAudio.wav", "video": "moscaDaFrutaVideo.mp4"},
    13: {"cientifico": "Isoptera", "foto": "cupimReal.jpg", "som": None, "video": "cupimVideo.mp4"},
    14: {"cientifico": "Heliconius erato", "foto": "borboletaCastanhaReal.jpg", "som": None, "video": "borboletaCastanhaVideo.mp4"}
}

# Injeta os arquivos reais dentro da memória do jogo
for ins in insetos:
    dw = dados_wiki.get(ins["id"])
    if dw:
        ins["nome_cientifico"] = dw["cientifico"]
        ins["foto_real"] = dw["foto"]
        ins["som"] = dw["som"]
        ins["video"] = dw["video"]

# =========================
# ORGANIZANDO POSIÇÕES DOS INSETOS NA TELA
# =========================
posicoes_padrao = [
    (LARGURA//5, ALTURA//4), (LARGURA//2, ALTURA//4), (4*LARGURA//5, ALTURA//4),
    (LARGURA//4, ALTURA//2), (3*LARGURA//4, ALTURA//2),
    (LARGURA//3, 3*ALTURA//4), (2*LARGURA//3, 3*ALTURA//4)
]

# Posições personalizadas para o Matagal
pos_matagal = {
    1: (LARGURA * 0.12, ALTURA * 0.85), # Tucandeira (Chão esquerdo, na terra)
    2: (LARGURA * 0.22, ALTURA * 0.58), # Saúva (Em cima do formigueiro!)
    3: (LARGURA * 0.12, ALTURA * 0.35), # Morpho Azul (Voando perto da árvore da esquerda)
    4: (LARGURA * 0.65, ALTURA * 0.60), # Bicho-Pau (Camuflado no tronco caído)
    5: (LARGURA * 0.88, ALTURA * 0.30), # Louva-Deus (Nas folhas do mamoeiro)
    6: (LARGURA * 0.70, ALTURA * 0.85), # Gafanhoto (No chão, na beira do rio)
    7: (LARGURA * 0.44, ALTURA * 0.45)  # Besouro Amendoim (Grudado no tronco da árvore central)
}

# Posições personalizadas para o Pântano (Calculadas para a arte nova!)
pos_pantano = {
    8: (LARGURA * 0.18, ALTURA * 0.65), # Besouro Hércules (No chão, na base da árvore escura da esquerda)
    9: (LARGURA * 0.82, ALTURA * 0.40), # Besouro Titã (Subindo no tronco da árvore da direita)
    10: (LARGURA * 0.38, ALTURA * 0.70), # Barata Gigante (Escondida na grama, mais ao centro)
    11: (LARGURA * 0.73, ALTURA * 0.60), # Percevejo (Perto das taboas/matinhos da direita)
    12: (LARGURA * 0.28, ALTURA * 0.25), # Mosca da Fruta (Voando perto dos cipós na esquerda)
    13: (LARGURA * 0.90, ALTURA * 0.72), # Cupim (No chão de terra, no canto inferior direito)
    14: (LARGURA * 0.60, ALTURA * 0.20)  # Borboleta Vermelha (Voando livre pelo céu no centro)
}

for inseto in insetos:
    if inseto["id"] in pos_matagal:
        px, py = pos_matagal[inseto["id"]]
    elif inseto["id"] in pos_pantano:
        px, py = pos_pantano[inseto["id"]]
    else:
        # Fallback de segurança (caso a gente adicione mais insetos depois)
        idx = (inseto["id"] - 1) % 7
        px, py = posicoes_padrao[idx]
        
    inseto["rect_local"] = pygame.Rect(int(px), int(py), 90, 90)

areas_mapa = [
    {
        "id": "matagal", 
        "nome": "Matagal Denso", 
        "cor": COR_MATAGAL, 
        "cor_nevoa": (255, 255, 255), 
        "rect_mundo": pygame.Rect(750, 600, 500, 350), 
        "img": imgs_insetos["img_thumb_matagal"],
        "fundo": img_fundo_matagal
    },
    {
        "id": "pantano", 
        "nome": "Pântano Sombrio", 
        "cor": COR_PANTANO, 
        "cor_nevoa": (255, 255, 255), 
        "rect_mundo": pygame.Rect(2400, 1100, 500, 350), 
        "img": imgs_insetos["img_thumb_pantano"],
        "fundo": img_fundo_pantano # <-- Agora o pântano tem o fundo dele!
    }
]

ESTADO_MAPA = 0
ESTADO_AREA = 1
ESTADO_INFO = 2
ESTADO_QUIZ = 3
ESTADO_RESULTADO = 4
ESTADO_CATALOGO = 5 
ESTADO_MENU = 6       
ESTADO_NOME = 7       
ESTADO_INTRO = 9
ESTADO_TUTORIAL_MAPA = 10
ESTADO_TUTORIAL_AREA = 11 # <-- NOVO ESTADO AQUI!
ESTADO_VITORIA = 17

# =========================
# VARIÁVEIS DOS NOVOS DIÁLOGOS
# =========================
primeira_vez_area = True

dialogos_area = [
    "Olha só, chegamos! Cada ambiente tem sua própria fauna secreta.",
    "Sua missão é observar com atenção e encontrar os insetos camuflados.",
    "Quando achar um, clique nele para investigarmos juntos. Boa sorte!"
]
pagina_dialogo_area = 0
texto_area_atual = ""
indice_letras_area = 0
timer_texto_area = 0
linha_pronta_area = False

# Variáveis para a fala do Cauã na tela de Resultado
texto_res_atual = ""
indice_letras_res = 0
timer_texto_res = 0
linha_pronta_res = False

nome_jogador = ""
pontuacao_total = 0
insetos_resolvidos = []
carregar_jogo() 

estado_atual = ESTADO_MENU if not nome_jogador else ESTADO_MAPA 
area_selecionada = None
inseto_selecionado = None
escolha_jogador = -1

# Variáveis do Menu de Configurações
menu_config_aberto = False
idiomas = ["Português (BR)", "Español"]
idioma_atual = 0
mostrando_creditos = False

# =========================
# SISTEMA DE TRADUÇÃO (PORTUGUÊS / ESPANHOL)
# =========================
TEXTOS = {
    "pt": {
        "menu_iniciar": "JOGAR",
        "nome_pergunta": "Qual é o seu nome, pesquisador(a)?",
        "nome_botao": "Começar Expedição",
        "btn_voltar_mapa": "Voltar ao Mapa",
        "ia_pesquisando": "A Inteligência Artificial está pesquisando...",
        "caua_guia": "Cauã (Guia) diz:",
        "caua_diz": "Cauã diz:",
        "btn_voltar": "Voltar",
        "btn_refazer": "Refazer Quiz",
        "btn_iniciar_quiz": "Iniciar Quiz (+{} pts)",
        "res_correto": "CORRETO!",
        "res_incorreto": "INCORRETO!",
        "res_ganhou": "Você ganhou +{} Pontos.",
        "res_acertou_nov": "Você acertou novamente!",
        "btn_continuar": "Continuar",
        "btn_cacar": "Bora caçar!",
        "btn_entendido": "Entendido!",
        "titulo_livro": "Livro Ilustrado da Biodiversidade",
        "btn_fechar_livro": "Fechar Livro",
        "btn_livro": "Livro Ilustrado",
        
        # --- CONFIGURAÇÕES DE ÁUDIO ---
        "titulo_config": "Configurações",
        "cfg_musica_off": "Desligar Música:",
        "cfg_musica_on": "Ligar Música:",
        "cfg_efeitos_off": "Desligar Efeitos:",
        "cfg_efeitos_on": "Ligar Efeitos:",
        
        # --- CRÉDITOS OFICIAIS ---
        "cfg_creditos": "Créditos",
        "cred_ifam": "Instituto Federal do Amazonas (IFAM)",
        "cred_campus": "Campus Manacapuru - 2026",
        "cred_orientador": "Orientador: Prof. Thiago Batista Moreira",
        "cred_angie": "Pesquisadora e Desenvolvedora: Angie",
        "cred_gabriel": "Dev. Secundário e Game Designer: Gabriel",
        
        # --- INTERFACE E WIKI ---
        "hud_pesq": "Pesquisador(a)",
        "hud_pontos": "Pontos",
        "mapa_matagal": "Matagal Denso",
        "mapa_pantano": "Pântano Sombrio",
        "wiki_cientifico": "Nome Científico:",
        "wiki_video": "Assistir Vídeo Real",
        "wiki_som": "Ouvir Som Real",
        "fechar_video": "Clique na tela para fechar o vídeo",
        
        # --- TÍTULOS DE PROGRESSÃO ---
        "titulo_1": "Estagiário(a)",
        "titulo_2": "Guia de Expedição",
        "titulo_3": "Biólogo(a) Sênior",
        "titulo_4": "Mestre da Amazônia",
        
        "wiki_tut_1": "Vejo que você já registrou algumas descobertas incríveis!",
        "wiki_tut_2": "Uma dica de ouro: se você clicar na foto de um inseto no Livro...",
        "wiki_tut_3": "...vai abrir a página da Enciclopédia dele, com fotos, sons e vídeos reais!",
        "wiki_tut_4": "Experimente clicar em algum para ver como é de verdade!",
        "btn_comecar": "Começar!",
        "btn_entrar": "Entrar na Floresta",
        
        "intro": [
            "Olá, explorador! Eu sou Cauã, seu guia local aqui na Amazônia.",
            "Seja muito bem-vindo ao ZooMind, o catálogo interativo da nossa biodiversidade!",
            "Nossa floresta é enorme e esconde segredos incríveis.",
            "A sua missão é encontrar os insetos e aprender tudo sobre eles com a nossa Inteligência Artificial.",
            "Preste muita atenção no que a IA disser, porque você terá que responder a um Quiz logo em seguida!",
            "Se você conseguir aprender sobre todos os insetos, receberá um Certificado oficial!",
            "Está pronto para a aventura? Vamos começar!"
        ],
        "discurso_final": [
            "Incrível! Você conseguiu registrar todos os insetos do nosso catálogo!",
            "Sua jornada pela floresta provou que você é um verdadeiro pesquisador.",
            "Lembre-se: conhecer a nossa biodiversidade é o primeiro passo para preservá-la.",
            "Como reconhecimento por todo o seu esforço, eu tenho uma surpresa...",
            "Você acaba de conquistar o título máximo do nosso projeto!",
            "Mas a aventura não acaba aqui. Você pode continuar explorando e refazendo os quizzes quando quiser.",
            "Foi uma honra ser seu guia. Muito obrigado por jogar, e até a próxima!"
        ],
        "tutorial_mapa": [
            "Este aqui é o mapa de navegação da nossa floresta!",
            "Você pode segurar o botão da tela e arrastar para explorar os arredores.",
            "Quando encontrar uma área destacada, como o Matagal ou o Pântano, basta clicar nela para entrar.",
            "Os insetos estão escondidos por lá. Vá em frente e comece sua pesquisa!"
        ],
        "tutorial_area": [
            "Olha só, chegamos! Cada ambiente tem sua própria fauna secreta.",
            "Sua missão é observar com atenção e encontrar os insetos camuflados.",
            "Quando achar um, clique nele para investigarmos juntos. Boa sorte!"
        ],
        "tutorial_catalogo": [
            "Este é o seu Livro Ilustrado da Biodiversidade!",
            "Aqui ficam registrados todos os insetos que você já descobriu e acertou no Quiz.",
            "Complete o álbum inteiro para se tornar um verdadeiro Mestre Pesquisador da Amazônia!"
        ]
    },
    
    "es": {
        "menu_iniciar": "JUGAR",
        "nome_pergunta": "¿Cuál es tu nombre, investigador(a)?",
        "nome_botao": "Comenzar Expedición",
        "btn_voltar_mapa": "Volver al Mapa",
        "ia_pesquisando": "La Inteligencia Artificial está investigando...",
        "caua_guia": "Cauã (Guía) dice:",
        "caua_diz": "Cauã dice:",
        "btn_voltar": "Volver",
        "btn_refazer": "Rehacer Quiz",
        "btn_iniciar_quiz": "Iniciar Quiz (+{} pts)",
        "res_correto": "¡CORRECTO!",
        "res_incorreto": "¡INCORRECTO!",
        "res_ganhou": "Ganaste +{} Puntos.",
        "res_acertou_nov": "¡Acertaste de nuevo!",
        "btn_continuar": "Continuar",
        "btn_cacar": "¡A cazar!",
        "btn_entendido": "¡Entendido!",
        "titulo_livro": "Libro Ilustrado de la Biodiversidad",
        "btn_fechar_livro": "Cerrar Libro",
        "btn_livro": "Libro Ilustrado",
        
        # --- CONFIGURAÇÕES DE ÁUDIO ---
        "titulo_config": "Configuraciones",
        "cfg_musica_off": "Apagar Música:",
        "cfg_musica_on": "Encender Música:",
        "cfg_efeitos_off": "Apagar Efectos:",
        "cfg_efeitos_on": "Encender Efectos:",
        
        # --- CRÉDITOS OFICIAIS ---
        "cfg_creditos": "Créditos",
        "cred_ifam": "Instituto Federal del Amazonas (IFAM)",
        "cred_campus": "Campus Manacapuru - 2026",
        "cred_orientador": "Orientador: Prof. Thiago Batista Moreira",
        "cred_angie": "Investigadora y Desarrolladora: Angie",
        "cred_gabriel": "Desarrollador Secundario y Game Designer: Gabriel",
        
        # --- INTERFACE E WIKI ---
        "hud_pesq": "Investigador(a)",
        "hud_pontos": "Puntos",
        "mapa_matagal": "Matorral Denso",
        "mapa_pantano": "Pantano Sombrío",
        "wiki_cientifico": "Nombre Científico:",
        "wiki_video": "Ver Video Real",
        "wiki_som": "Escuchar Sonido Real",
        "fechar_video": "Haz clic en la pantalla para cerrar el video",
        
        # --- TÍTULOS DE PROGRESSÃO ---
        "titulo_1": "Pasante",
        "titulo_2": "Guía de Expedición",
        "titulo_3": "Biólogo(a) Sénior",
        "titulo_4": "Maestro(a) de la Amazonía",
        
        "wiki_tut_1": "¡Veo que ya has registrado algunos descubrimientos increíbles!",
        "wiki_tut_2": "Un consejo de oro: si haces clic en la foto de un insecto en el Libro...",
        "wiki_tut_3": "...¡se abrirá su página de Enciclopedia, con fotos, sonidos y videos reales!",
        "wiki_tut_4": "¡Intenta hacer clic en alguno para ver cómo es en la vida real!",
        "btn_comecar": "¡Comenzar!",
        "btn_entrar": "¡Entrar al Bosque!",
        
        "intro": [
            "¡Hola, explorador! Soy Cauã, tu guía local aquí en la Amazonía.",
            "¡Sé muy bienvenido a ZooMind, el catálogo interactivo de nuestra biodiversidad!",
            "Nuestra selva es enorme y esconde secretos increíbles.",
            "Tu misión es encontrar los insectos y aprender todo sobre ellos con nuestra Inteligencia Artificial.",
            "¡Presta mucha atención a lo que diga la IA, porque tendrás que responder un Quiz justo después!",
            "¡Si logras aprender sobre todos los insectos, recibirás un Certificado oficial!",
            "¿Estás listo para la aventura? ¡Vamos a empezar!"
        ],
        "discurso_final": [
            "¡Increíble! ¡Lograste registrar todos los insectos de nuestro catálogo!",
            "Tu viaje por la selva ha demostrado que eres un verdadero investigador.",
            "Recuerda: conocer nuestra biodiversidad es el primer paso para preservarla.",
            "Como reconocimiento a todo tu esfuerzo, tengo una sorpresa...",
            "¡Acabas de conquistar el título máximo de nuestro proyecto!",
            "Pero la aventura no termina aquí. Puedes seguir explorando y rehaciendo los quizzes cuando quieras.",
            "Fue un honor ser tu guía. ¡Muchas gracias por jugar, y hasta la próxima!"
        ],
        "tutorial_mapa": [
            "¡Este es el mapa de navegación de nuestra selva!",
            "Puedes mantener presionado el botón en la pantalla y arrastrar para explorar los alrededores.",
            "Cuando encuentres un área destacada, como el Matorral o el Pantano, solo haz clic en ella para entrar.",
            "Los insectos están escondidos por ahí. ¡Adelante, comienza tu investigación!"
        ],
        "tutorial_area": [
            "¡Mira, llegamos! Cada ambiente tiene su propia fauna secreta.",
            "Tu misión es observar con atención y encontrar los insectos camuflados.",
            "Cuando encuentres uno, haz clic en él para que investiguemos juntos. ¡Buena suerte!"
        ],
        "tutorial_catalogo": [
            "¡Este es tu Libro Ilustrado de la Biodiversidad!",
            "Aquí quedan registrados todos los insectos que ya descubriste y acertaste en el Quiz.",
            "¡Completa el álbum entero para convertirte en un verdadero Maestro Investigador de la Amazonía!"
        ]
    }
}

# Esta é a função mágica! Ela checa o idioma atual e busca o texto correto.
def t(chave):
    idioma = "pt" if idioma_atual == 0 else "es"
    return TEXTOS[idioma].get(chave, chave)

fade_ativo = False
fade_alpha = 0
fade_sentido = "OUT"
estado_destino_fade = None
duracao_fade = 3 
timer_intro = 0

arrastando = False
inicio_arrasto_x, inicio_arrasto_y = 0, 0
camera_x_inicial, camera_y_inicial = 0, 0
teve_movimento = False

dialogos_cauã = [
    "Olá, explorador! Eu sou Cauã, seu guia local aqui na Amazônia.",
    "Seja muito bem-vindo ao ZooMind, o catálogo interativo da nossa biodiversidade!",
    "Nossa floresta é enorme e esconde segredos incríveis.",
    "A sua missão é encontrar os insetos e aprender tudo sobre eles com a nossa Inteligência Artificial.",
    "Preste muita atenção no que a IA disser, porque você terá que responder a um Quiz logo em seguida!",
    "Está pronto para a aventura? Vamos começar!"
]
pagina_dialogo = 0
texto_intro_atual = ""
indice_letras = 0
timer_texto = 0
linha_pronta = False

pagina_dialogo_final = 0
texto_final_atual = ""
indice_letras_final = 0
timer_texto_final = 0
linha_pronta_final = False

dialogos_mapa = [
    "Este aqui é o mapa de navegação da nossa floresta!",
    "Você pode segurar o botão da tela e arrastar para explorar os arredores.",
    "Quando encontrar uma área destacada, como o Matagal ou o Pântano, basta clicar nela para entrar.",
    "Os insetos estão escondidos por lá. Vá em frente e comece sua pesquisa!"
]
pagina_dialogo_mapa = 0
texto_mapa_atual = ""
indice_letras_mapa = 0
timer_texto_mapa = 0
linha_pronta_mapa = False

# A IA OBRIGADA A RETORNAR EXPLICAÇÕES VÁLIDAS COM SISTEMA ANTI-CRASH!
def buscar_dados_ia(inseto):
    # 1. Sorteia uma chave da sua nova lista!
    chave_sorteada = random.choice(CHAVES_API_GEMINI)
    
    # 2. Agora o código verifica a chave que acabou de ser sorteada
    if not chave_sorteada or chave_sorteada == "":
        print("❌ A chave de API não foi colocada no código! Usando banco offline...")
        
        # O TRUQUE DE MESTRE APLICADO AO MODO OFFLINE PURO
        if "info_pt" not in inseto:
            inseto["info_pt"] = inseto["info"]
            inseto["pergunta_pt"] = inseto.get("pergunta", "")
            inseto["opcoes_pt"] = inseto.get("opcoes", [])
            inseto["explicacao_pt"] = inseto.get("explicacao", "")
        
        if idioma_atual == 1:
            inseto["info"] = inseto.get("info_es", inseto["info_pt"])
            inseto["pergunta"] = inseto.get("pergunta_es", inseto["pergunta_pt"])
            inseto["opcoes"] = inseto.get("opcoes_es", inseto["opcoes_pt"])
            inseto["explicacao"] = inseto.get("explicacao_es", inseto["explicacao_pt"])
        else:
            inseto["info"] = inseto["info_pt"]
            inseto["pergunta"] = inseto["pergunta_pt"]
            inseto["opcoes"] = inseto["opcoes_pt"]
            inseto["explicacao"] = inseto["explicacao_pt"]
            
        inseto["dados_prontos"] = True
        inseto["buscando"] = False
        return

    # Manda a ordem pro Gemini na língua certa e com o NOME certo!
    idioma_str = "Português do Brasil" if idioma_atual == 0 else "Espanhol"
    nome_para_ia = inseto["nome_es"] if idioma_atual == 1 else inseto["nome"]
    
    prompt = (
        f"Você é Cauã, um guia da Amazônia falando com crianças e adolescentes. "
        f"Gere uma curiosidade divertida, super fácil de entender e sem jargões científicos difíceis sobre o inseto: {nome_para_ia}. "
        "⚠️ IMPORTANTE: A curiosidade (campo 'info') deve ser CURTA, contendo no máximo 3 frases curtas (cerca de 200 caracteres), para caber na caixa de texto do jogo! "
        "A pergunta do quiz deve ser um desafio legal baseado nessa curiosidade, e as opções não podem ser muito óbvias. "
        f"O TEXTO INTEIRO DA RESPOSTA (INCLUINDO AS OPÇÕES DO QUIZ) DEVE SER ESCRITO EM {idioma_str.upper()}. "
        "Retorne APENAS o código JSON puro, sem crases, sem a palavra json no início e sem formatação markdown.\n"
        "Siga ESTRITAMENTE este modelo exato (com as exatas mesmas chaves):\n"
        "{\n"
        '  "info": "Texto da curiosidade curto aqui",\n'
        '  "pergunta": "Texto da pergunta aqui",\n'
        '  "opcoes": ["A) Opção 1", "B) Opção 2", "C) Opção 3"],\n'
        '  "resposta_correta": 0,\n'
        '  "explicacao": "Explicação biológica direta aqui. NUNCA use palavras como \'Isso mesmo\', \'Correto\' ou \'Parabéns\'."\n'
        "}"
    )
    
    cabecalho = {'Content-Type': 'application/json'}
    dados = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.8, 
            "maxOutputTokens": 2500 # <- ALMENTADO DRASTICAMENTE PARA NÃO CORTAR!
        }
    }
    # Sorteia uma chave diferente a cada clique do jogador
    chave_sorteada = random.choice(CHAVES_API_GEMINI)
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.6-flash:generateContent?key={chave_sorteada.strip()}"
    try:
        print(f"Buscando curiosidade avançada para {nome_para_ia}...")
        resposta_web = requests.post(url, headers=cabecalho, json=dados, timeout=20)
        
        if resposta_web.status_code == 200:
            resposta_json = resposta_web.json()
            if 'error' not in resposta_json:
                texto_resposta = resposta_json['candidates'][0]['content']['parts'][0]['text']
                texto_limpo = texto_resposta.strip().replace("```json", "").replace("```", "").strip()
                
                # Tenta ler a resposta da IA
                dados_ia = json.loads(texto_limpo)
                inseto["info"] = [dados_ia["info"]]
                inseto["pergunta"] = dados_ia["pergunta"]
                inseto["opcoes"] = dados_ia["opcoes"]
                inseto["resposta_correta"] = int(dados_ia["resposta_correta"])
                inseto["explicacao"] = dados_ia.get("explicacao", "")
                
                print(f"✅ SUCESSO! A IA gerou a pergunta para {nome_para_ia}!")
                inseto["dados_prontos"] = True
                inseto["buscando"] = False
                return # DEU CERTO! Sai da função aqui e não roda o offline!
        else:
            print(f"❌ Erro do Servidor do Google ({resposta_web.status_code})")
            
    except Exception as e:
        print(f"❌ Falha na conexão ou na leitura da IA: {e}")

        
    # ========================================================
    # SISTEMA DE EMERGÊNCIA (OFFLINE / BILÍNGUE)
    # Se a internet cair, der Erro 503 ou o JSON falhar, o código cai aqui!
    # ========================================================
    print("⚠️ Ativando curiosidade offline de segurança...")
    
    # Cofre de segurança para não perder o PT original
    if "info_pt" not in inseto:
        inseto["info_pt"] = inseto["info"]
        inseto["pergunta_pt"] = inseto.get("pergunta", "")
        inseto["opcoes_pt"] = inseto.get("opcoes", [])
        inseto["explicacao_pt"] = inseto.get("explicacao", "")
    
    # Aplica o idioma correto na força!
    if idioma_atual == 1:
        inseto["info"] = inseto.get("info_es", inseto["info_pt"])
        inseto["pergunta"] = inseto.get("pergunta_es", inseto["pergunta_pt"])
        inseto["opcoes"] = inseto.get("opcoes_es", inseto["opcoes_pt"])
        inseto["explicacao"] = inseto.get("explicacao_es", inseto["explicacao_pt"])
    else:
        inseto["info"] = inseto["info_pt"]
        inseto["pergunta"] = inseto["pergunta_pt"]
        inseto["opcoes"] = inseto["opcoes_pt"]
        inseto["explicacao"] = inseto["explicacao_pt"]
        
    inseto["dados_prontos"] = True 
    inseto["buscando"] = False
        

clock = pygame.time.Clock()

carregar_jogo()

tocar_proxima_musica()
if som_natureza and efeitos_ligados:
    som_natureza.play(loops=-1)

estado_atual = ESTADO_MENU

canal_animal = None
musica_pausada_pelo_animal = False

pontuacao_total = 300

while True:
    tela.fill((0, 0, 0))
    posicao_mouse = pygame.mouse.get_pos()
    clicou = False
    pressionou_enter = False

    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            salvar_jogo()
            pygame.quit(); sys.exit()
            
        # --- NOVO: TROCA A MÚSICA QUANDO A ATUAL ACABAR ---
        if evento.type == EVENTO_FIM_MUSICA:
            tocar_proxima_musica()
            
        if evento.type == pygame.KEYDOWN:
            if evento.key == pygame.K_ESCAPE: 
                salvar_jogo()
                pygame.quit(); sys.exit()
                
            if estado_atual == ESTADO_NOME and not fade_ativo and not menu_config_aberto:
                if evento.key == pygame.K_BACKSPACE:
                    nome_jogador = nome_jogador[:-1]
                elif evento.key == pygame.K_RETURN:
                    if len(nome_jogador.strip()) > 0:
                        salvar_jogo()
                        fade_ativo = True
                        fade_sentido = "OUT"
                        fade_alpha = 0
                        estado_destino_fade = ESTADO_INTRO
                        timer_intro = 0 
                else:
                    if len(nome_jogador) < 15:
                        nome_jogador += evento.unicode
                        
            if estado_atual in [ESTADO_INTRO, ESTADO_TUTORIAL_MAPA] and not fade_ativo and not menu_config_aberto:
                if evento.key in [pygame.K_RETURN, pygame.K_SPACE]:
                    pressionou_enter = True
            
        if estado_atual == ESTADO_MAPA and not fade_ativo:
            if evento.type == pygame.MOUSEBUTTONDOWN and evento.button == 1:
                if not menu_config_aberto:
                    arrastando = True
                    inicio_arrasto_x, inicio_arrasto_y = evento.pos
                    camera_x_inicial, camera_y_inicial = camera_x, camera_y
                    teve_movimento = False
            elif evento.type == pygame.MOUSEMOTION:
                if arrastando:
                    dist_x = evento.pos[0] - inicio_arrasto_x
                    dist_y = evento.pos[1] - inicio_arrasto_y
                    camera_x = max(0, min(camera_x_inicial - dist_x, LARGURA_MUNDO - LARGURA))
                    camera_y = max(0, min(camera_y_inicial - dist_y, ALTURA_MUNDO - ALTURA))
                    if abs(dist_x) > 5 or abs(dist_y) > 5:
                        teve_movimento = True
            elif evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                arrastando = False
                if not teve_movimento:
                    clicou = True
        else:
            if evento.type == pygame.MOUSEBUTTONUP and evento.button == 1:
                clicou = True

    clicou_acao = clicou and not menu_config_aberto
    pressionou_enter_acao = pressionou_enter and not menu_config_aberto

    # ==========================================
    # TELAS DO JOGO
    # ==========================================
    
    if estado_atual == ESTADO_MENU:
        if img_menu_fundo:
            tela.blit(img_menu_fundo, (0, 0))
        else:
            tela.fill(COR_SELVA)
            
        # --- NOVA LOGO EM IMAGEM ---
        logo_x = (LARGURA // 2) - (img_logo.get_width() // 2)
        logo_y = 120  # Distância do topo da tela
        tela.blit(img_logo, (logo_x, logo_y))
        
        # Botão de Iniciar Inteligente!
        btn_jogar = pygame.Rect((LARGURA // 2) - 200, ALTURA // 2 + 50, 400, 100)
        if desenhar_botao(tela, btn_jogar, t("menu_iniciar"), fonte_titulo, posicao_mouse, clicou_acao):
            # O jogo checa se você já tem um nome salvo!
            if nome_jogador.strip() != "":
                # Se já tem nome, joga a cortina preta e vai DIRETO pro mapa!
                if not fade_ativo:
                    fade_ativo = True
                    fade_sentido = "OUT"
                    fade_alpha = 0
                    estado_destino_fade = ESTADO_MAPA
            else:
                # Se não tem nome (primeira vez), vai para a tela de nome!
                estado_atual = ESTADO_NOME
                
        # --- VERSÃO DO JOGO NO CANTO ESQUERDO ---
        txt_versao = "Versão 1.0" if idioma_atual == 0 else "Versión 1.0"
        versao_render = fonte_pequena.render(txt_versao, True, (255, 255, 255))
        # Sombreado leve para não sumir no fundo verde
        sombra_versao = fonte_pequena.render(txt_versao, True, (0, 0, 0))
        tela.blit(sombra_versao, (22, ALTURA - 38))
        tela.blit(versao_render, (20, ALTURA - 40))

    elif estado_atual == ESTADO_NOME:
        if img_menu_fundo:
            tela.blit(img_menu_fundo, (0, 0))
        else:
            tela.fill(COR_SELVA)
            
        texto_pergunta = fonte_titulo.render(t("nome_pergunta"), True, (255, 255, 255))
        cx_pergunta = (LARGURA // 2) - (texto_pergunta.get_width() // 2)
        desenhar_texto_sombreado(tela, t("nome_pergunta"), fonte_titulo, (255, 255, 255), cx_pergunta, ALTURA // 3)
        
        caixa_texto = pygame.Rect((LARGURA // 2) - 300, (ALTURA // 2) - 40, 600, 80)
        desenhar_janela(tela, caixa_texto, COR_UI_FUNDO)
        
        texto_digitado = fonte_titulo.render(nome_jogador, True, COR_TEXTO)
        cx_digitado = caixa_texto.x + (caixa_texto.width // 2) - (texto_digitado.get_width() // 2)
        tela.blit(texto_digitado, (cx_digitado, caixa_texto.y + 20))
        
        if pygame.time.get_ticks() % 1000 < 500:
            pygame.draw.line(tela, COR_TEXTO, (cx_digitado + texto_digitado.get_width() + 5, caixa_texto.y + 15), 
                             (cx_digitado + texto_digitado.get_width() + 5, caixa_texto.y + 65), 5)

        pode_comecar = len(nome_jogador.strip()) > 0
        btn_comecar = pygame.Rect((LARGURA // 2) - 250, ALTURA // 2 + 100, 500, 80)
        
        # Olha a fonte_titulo ali depois do t("nome_botao")!
        if desenhar_botao(tela, btn_comecar, t("nome_botao"), fonte_titulo, posicao_mouse, clicou_acao, ativo=pode_comecar):
            if not fade_ativo:
                salvar_jogo()
                fade_ativo = True
                fade_sentido = "OUT"
                fade_alpha = 0
                estado_destino_fade = ESTADO_INTRO
                timer_intro = 0

    elif estado_atual == ESTADO_INTRO:
        tela.fill((255, 255, 255))
        
        if timer_intro < 80:
            if not fade_ativo:
                timer_intro += 1
        else:
            altura_caixa = 260
            margem = 50
            caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
            desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
            
            tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 5))
            
            texto_nome_guia = fonte_pequena.render(t("caua_diz"), True, COR_BOTAO)
            tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
            
            # Ele puxa a lista 'intro' do dicionário e pega a página atual!
            texto_pagina_completo = t("intro")[pagina_dialogo]
            
            if (pressionou_enter_acao or clicou_acao) and not linha_pronta:
                indice_letras = len(texto_pagina_completo)
                texto_intro_atual = texto_pagina_completo
                linha_pronta = True
                pressionou_enter = False
                clicou_acao = False
            
            if indice_letras < len(texto_pagina_completo):
                timer_texto += 1
                if timer_texto > 1: 
                    indice_letras += 1
                    texto_intro_atual = texto_pagina_completo[:indice_letras]
                    timer_texto = 0
            else:
                linha_pronta = True
                
            palavras = texto_intro_atual.split(' ')
            linha_atual = ""
            linhas = []
            for palavra in palavras:
                teste_linha = linha_atual + palavra + " "
                if fonte_texto.size(teste_linha)[0] < caixa_rect.width - 250: 
                    linha_atual = teste_linha
                else:
                    linhas.append(linha_atual)
                    linha_atual = palavra + " "
            linhas.append(linha_atual)
            
            for i, linha in enumerate(linhas):
                texto_render = fonte_texto.render(linha, True, COR_TEXTO)
                tela.blit(texto_render, (caixa_rect.x + 200, caixa_rect.y + 80 + (i * 45)))
                
            if linha_pronta:
                eh_ultima_pagina = pagina_dialogo == len(dialogos_cauã) - 1
                txt_btn = t("btn_entrar") if eh_ultima_pagina else t("btn_continuar")
                btn_ok = pygame.Rect(caixa_rect.right - 300, caixa_rect.bottom - 80, 260, 60)
                
                if desenhar_botao(tela, btn_ok, txt_btn, fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                    if not fade_ativo:
                        if eh_ultima_pagina:
                            fade_ativo = True
                            fade_sentido = "OUT"
                            fade_alpha = 0
                            estado_destino_fade = ESTADO_TUTORIAL_MAPA
                        else:
                            pagina_dialogo += 1
                            indice_letras = 0
                            texto_intro_atual = ""
                            linha_pronta = False

    elif estado_atual == ESTADO_TUTORIAL_MAPA:
        tela.blit(cenario_img, (-camera_x, -camera_y))
        for area in areas_mapa:
            rect_tela = area["rect_mundo"].copy()
            rect_tela.x -= camera_x
            rect_tela.y -= camera_y
            if rect_tela.right > 0 and rect_tela.left < LARGURA and rect_tela.bottom > 0 and rect_tela.top < ALTURA:
               
                # Usa nossa nova função da Névoa Esfumaçada
                desenhar_portal_com_nevoa(tela, rect_tela, area.get("img"), area["cor_nevoa"])
                
                # TRADUZIDO: Puxa o nome do mapa baseado no ID dele!
                nome_traduzido = t("mapa_" + area["id"])
                texto_area = fonte_titulo.render(nome_traduzido, True, (255, 255, 255))
                cx = rect_tela.x + (rect_tela.width // 2) - (texto_area.get_width() // 2)
                cy = rect_tela.y + (rect_tela.height // 2) - (texto_area.get_height() // 2)
                
                # DESENHA O TEXTO APENAS UMA VEZ! (Se tiver outro 'desenhar_texto...' embaixo, APAGUE!)
                desenhar_texto_sombreado(tela, nome_traduzido, fonte_titulo, (255, 255, 255), cx, cy)
                
                # TRADUZIDO: Puxa o nome do mapa baseado no ID dele!
                nome_traduzido = t("mapa_" + area["id"])
                texto_area = fonte_titulo.render(nome_traduzido, True, (255, 255, 255))
                cx = rect_tela.x + (rect_tela.width // 2) - (texto_area.get_width() // 2)
                cy = rect_tela.y + (rect_tela.height // 2) - (texto_area.get_height() // 2)
                
                desenhar_texto_sombreado(tela, nome_traduzido, fonte_titulo, (255, 255, 255), cx, cy)


        fundo_escuro = pygame.Surface((LARGURA, ALTURA))
        fundo_escuro.fill((0, 0, 0))
        fundo_escuro.set_alpha(100)
        tela.blit(fundo_escuro, (0,0))

        altura_caixa = 260
        margem = 50
        caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
        desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
        tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 5))
        
        texto_nome_guia = fonte_pequena.render(t("caua_diz"), True, COR_BOTAO)
        tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
        
        texto_pagina_completo = t("tutorial_mapa")[pagina_dialogo_mapa]
        
        if (pressionou_enter_acao or clicou_acao) and not linha_pronta_mapa:
            indice_letras_mapa = len(texto_pagina_completo)
            texto_mapa_atual = texto_pagina_completo
            linha_pronta_mapa = True
            pressionou_enter_acao = False
            clicou_acao = False
        
        if indice_letras_mapa < len(texto_pagina_completo):
            timer_texto_mapa += 1
            if timer_texto_mapa > 1: 
                indice_letras_mapa += 1
                texto_mapa_atual = texto_pagina_completo[:indice_letras_mapa]
                timer_texto_mapa = 0
        else:
            linha_pronta_mapa = True
            
        palavras = texto_mapa_atual.split(' ')
        linha_atual = ""
        linhas = []
        for palavra in palavras:
            teste_linha = linha_atual + palavra + " "
            if fonte_texto.size(teste_linha)[0] < caixa_rect.width - 250: 
                linha_atual = teste_linha
            else:
                linhas.append(linha_atual)
                linha_atual = palavra + " "
        linhas.append(linha_atual)
        
        for i, linha in enumerate(linhas):
            texto_render = fonte_texto.render(linha, True, COR_TEXTO)
            tela.blit(texto_render, (caixa_rect.x + 200, caixa_rect.y + 80 + (i * 45)))
            
        if linha_pronta_mapa:
            # 1. Usa a variável correta com "_mapa" e verifica o tamanho pelo tradutor t()!
            eh_ultima = (pagina_dialogo_mapa == len(t("tutorial_mapa")) - 1)
            
            # 2. Puxa o texto "Entrar na Floresta" ou "Continuar"
            txt_btn = t("btn_entrar") if eh_ultima else t("btn_continuar")
            
            # 3. Alargamos o botão para 240 pixels (cabe a frase em espanhol folgada)
            btn_ok = pygame.Rect(caixa_rect.right - 270, caixa_rect.bottom - 80, 240, 60)
            
            if desenhar_botao(tela, btn_ok, txt_btn, fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                if eh_ultima:
                    estado_atual = ESTADO_MAPA
                else:
                    # Tem que zerar todas as variáveis com "_mapa" para a próxima página do diálogo!
                    pagina_dialogo_mapa += 1
                    indice_letras_mapa = 0
                    texto_mapa_atual = ""
                    linha_pronta_mapa = False

    elif estado_atual == ESTADO_MAPA:
        tela.blit(cenario_img, (-camera_x, -camera_y))
        
        for area in areas_mapa:
            rect_tela = area["rect_mundo"].copy()
            rect_tela.x -= camera_x
            rect_tela.y -= camera_y
            if rect_tela.right > 0 and rect_tela.left < LARGURA and rect_tela.bottom > 0 and rect_tela.top < ALTURA:
                # Usa nossa nova função da Névoa Esfumaçada
                desenhar_portal_com_nevoa(tela, rect_tela, area.get("img"), area["cor_nevoa"])
                
                # TRADUZIDO: Puxa o nome do mapa baseado no ID dele!
                nome_traduzido = t("mapa_" + area["id"])
                texto_area = fonte_titulo.render(nome_traduzido, True, (255, 255, 255))
                cx = rect_tela.x + (rect_tela.width // 2) - (texto_area.get_width() // 2)
                cy = rect_tela.y + (rect_tela.height // 2) - (texto_area.get_height() // 2)
                
                # DESENHA O TEXTO APENAS UMA VEZ! (Se tiver outro 'desenhar_texto...' embaixo, APAGUE!)
                desenhar_texto_sombreado(tela, nome_traduzido, fonte_titulo, (255, 255, 255), cx, cy)
                
                if clicou_acao and rect_tela.collidepoint(posicao_mouse) and not fade_ativo:
                    btn_cat_rect = pygame.Rect(LARGURA - 320, 30, 280, 65)
                    if not btn_cat_rect.collidepoint(posicao_mouse):
                        area_selecionada = area
                        # Lógica da primeira vez!
                        if primeira_vez_area:
                            fade_ativo = True
                            fade_sentido = "OUT"
                            fade_alpha = 0
                            estado_destino_fade = ESTADO_TUTORIAL_AREA
                            timer_intro = 0 # Reutilizamos o cronômetro para a pausa dramática!
                        else:
                            estado_atual = ESTADO_AREA
    
    elif estado_atual == ESTADO_TUTORIAL_AREA:
        # Desenha a área escurecida no fundo
        desenhar_fundo_escurecido(tela, area_selecionada, insetos, imgs_insetos)

        # Conta 2 segundos (120 frames) ANTES de mostrar o Cauã
        if timer_intro < 120:
            if not fade_ativo:
                timer_intro += 1
        else:
            altura_caixa = 260
            margem = 50
            caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
            desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
            tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 5))
            
            texto_nome_guia = fonte_pequena.render(t("caua_diz"), True, COR_BOTAO)
            tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
            
            texto_pagina_completo = t("tutorial_area")[pagina_dialogo_area]
            
            if (pressionou_enter_acao or clicou_acao) and not linha_pronta_area:
                indice_letras_area = len(texto_pagina_completo)
                texto_area_atual = texto_pagina_completo
                linha_pronta_area = True
                pressionou_enter_acao = False
                clicou_acao = False
            
            if indice_letras_area < len(texto_pagina_completo):
                timer_texto_area += 1
                if timer_texto_area > 1: 
                    indice_letras_area += 1
                    texto_area_atual = texto_pagina_completo[:indice_letras_area]
                    timer_texto_area = 0
            else:
                linha_pronta_area = True
                
            palavras = texto_area_atual.split(' ')
            linha_atual = ""
            linhas = []
            for palavra in palavras:
                teste_linha = linha_atual + palavra + " "
                if fonte_texto.size(teste_linha)[0] < caixa_rect.width - 250: 
                    linha_atual = teste_linha
                else:
                    linhas.append(linha_atual)
                    linha_atual = palavra + " "
            linhas.append(linha_atual)
            
            for i, linha in enumerate(linhas):
                texto_render = fonte_texto.render(linha, True, COR_TEXTO)
                tela.blit(texto_render, (caixa_rect.x + 200, caixa_rect.y + 80 + (i * 45)))
                
            if linha_pronta_area:
                eh_ultima_pagina = pagina_dialogo_area == len(dialogos_area) - 1
                txt_btn = t("btn_cacar") if eh_ultima_pagina else t("btn_continuar")
                btn_ok = pygame.Rect(caixa_rect.right - 220, caixa_rect.bottom - 80, 180, 60)
                
                if desenhar_botao(tela, btn_ok, txt_btn, fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                    if eh_ultima_pagina:
                        primeira_vez_area = False 
                        salvar_jogo() # <-- Salva no JSON que você já viu o tutorial!
                        estado_atual = ESTADO_AREA
                    else:
                        pagina_dialogo_area += 1
                        indice_letras_area = 0
                        texto_area_atual = ""
                        linha_pronta_area = False

    elif estado_atual == ESTADO_AREA:
        # Desenha a imagem de fundo se ela existir; se não, pinta a cor sólida (para o pântano)
        if area_selecionada.get("fundo"):
            tela.blit(area_selecionada["fundo"], (0, 0))
        else:
            desenhar_fundo_escurecido(tela, area_selecionada, insetos, imgs_insetos)
            
        for inseto in insetos:
            if inseto["area_id"] == area_selecionada["id"]:
                
                # A LINHA QUE TINHA SUMIDO: Puxa a imagem do inseto!
                img_inseto = imgs_insetos[inseto["img_key"]]
                
                # Desenha o inseto
                tela.blit(img_inseto, (inseto["rect_local"].x, inseto["rect_local"].y))
                
                if clicou_acao and inseto["rect_local"].collidepoint(posicao_mouse):
                    inseto_selecionado = inseto
                    estado_atual = ESTADO_INFO
                    
                    if not inseto_selecionado.get("dados_prontos", False) and not inseto_selecionado.get("buscando", False):
                        inseto_selecionado["buscando"] = True
                        # Mudamos de "t" para "thread_ia" para não apagar a função de tradução!
                        thread_ia = threading.Thread(target=buscar_dados_ia, args=(inseto_selecionado,))
                        thread_ia.start()

        botao_voltar = pygame.Rect(40, 40, 350, 70)
        # TRADUZIDO: Agora ele usa a chave 'btn_voltar_mapa'
        if desenhar_botao(tela, botao_voltar, t("btn_voltar_mapa"), fonte_titulo, posicao_mouse, clicou_acao):
            estado_atual = ESTADO_MAPA
            area_selecionada = None

    elif estado_atual == ESTADO_INFO:
        desenhar_fundo_escurecido(tela, area_selecionada, insetos, imgs_insetos)
        
        popup_largura, popup_altura = 900, 700
        popup_x = (LARGURA // 2) - (popup_largura // 2)
        popup_y = (ALTURA // 2) - (popup_altura // 2)
        popup_rect = pygame.Rect(popup_x, popup_y, popup_largura, popup_altura)
        
        desenhar_janela(tela, popup_rect, COR_UI_FUNDO)
        
        rect_foto = pygame.Rect(popup_rect.x + 50, popup_rect.y + 50, 150, 150)
        img_grande = pygame.transform.smoothscale(imgs_insetos[inseto_selecionado["img_key"]], (150, 150))
        tela.blit(img_grande, (rect_foto.x, rect_foto.y))
        
        # O JOGO AGORA LÊ O IDIOMA ANTES DE ESCREVER O NOME!
        nome_exibir = inseto_selecionado["nome_es"] if idioma_atual == 1 else inseto_selecionado["nome"]
        texto_nome = fonte_titulo.render(nome_exibir, True, COR_TEXTO)
        
        tela.blit(texto_nome, (popup_rect.x + 230, popup_rect.y + 60))
        
        pos_y = popup_rect.y + 250
        # TRADUZIDO: Nome do guia
        tela.blit(fonte_texto.render(t("caua_guia"), True, COR_BOTAO), (popup_rect.x + 50, pos_y - 40))
        
        if inseto_selecionado.get("buscando", False):
            # TRADUZIDO: Tela de carregamento
            texto_carregando = fonte_texto.render(t("ia_pesquisando"), True, COR_TEXTO)
            tela.blit(texto_carregando, (popup_rect.x + 50, pos_y))
            botao_fechar = pygame.Rect(popup_rect.x + 480, popup_rect.y + 580, 370, 70)
            if desenhar_botao(tela, botao_fechar, t("btn_voltar"), fonte_titulo, posicao_mouse, clicou_acao):
                estado_atual = ESTADO_AREA
        else:
            for linha_info in inseto_selecionado["info"]:
                palavras = linha_info.split(' ')
                linha_atual = ""
                largura_maxima = popup_rect.width - 100 
                
                for palavra in palavras:
                    teste_linha = linha_atual + palavra + " "
                    if fonte_texto.size(teste_linha)[0] < largura_maxima:
                        linha_atual = teste_linha
                    else:
                        tela.blit(fonte_texto.render(linha_atual, True, COR_TEXTO), (popup_rect.x + 50, pos_y))
                        pos_y += 45
                        linha_atual = palavra + " "
                
                if linha_atual:
                    tela.blit(fonte_texto.render(linha_atual, True, COR_TEXTO), (popup_rect.x + 50, pos_y))
                    pos_y += 45
                
            ja_fez = inseto_selecionado["id"] in insetos_resolvidos
            # TRADUZIDO: Botões de Iniciar Quiz ou Refazer
            texto_btn_quiz = t("btn_refazer") if ja_fez else t("btn_iniciar_quiz").format(inseto_selecionado['pontos'])
            
            # Definimos o tamanho dos botões e o espaço entre eles
            largura_btn = 350
            altura_btn = 75
            espaco = 40

            # O jogo calcula o centro exato da caixa branca automaticamente
            centro_x = popup_rect.centerx

            # O botão esquerdo recua a partir do centro
            botao_quiz = pygame.Rect(centro_x - largura_btn - (espaco // 2), popup_rect.bottom - 120, largura_btn, altura_btn)

            # O botão direito avança a partir do centro
            botao_fechar = pygame.Rect(centro_x + (espaco // 2), popup_rect.bottom - 120, largura_btn, altura_btn)

        # Trocamos a fonte para 'fonte_texto' para as letras ficarem mais legíveis!
            if desenhar_botao(tela, botao_quiz, texto_btn_quiz, fonte_texto, posicao_mouse, clicou_acao):
                estado_atual = ESTADO_QUIZ

            if desenhar_botao(tela, botao_fechar, t("btn_voltar"), fonte_texto, posicao_mouse, clicou_acao):
                estado_atual = ESTADO_AREA

    elif estado_atual == ESTADO_QUIZ:
        desenhar_fundo_escurecido(tela, area_selecionada, insetos, imgs_insetos)
        popup_largura, popup_altura = 1000, 700
        popup_x = (LARGURA // 2) - (popup_largura // 2)
        popup_y = (ALTURA // 2) - (popup_altura // 2)
        popup_rect = pygame.Rect(popup_x, popup_y, popup_largura, popup_altura)
        desenhar_janela(tela, popup_rect, COR_UI_FUNDO)
        
        palavras_pergunta = inseto_selecionado["pergunta"].split(' ')
        linha_pergunta = ""
        linhas_renderizadas = []
        largura_max_pergunta = popup_rect.width - 100
        
        for palavra in palavras_pergunta:
            teste_linha = linha_pergunta + palavra + " "
            if fonte_texto.size(teste_linha)[0] < largura_max_pergunta:
                linha_pergunta = teste_linha
            else:
                linhas_renderizadas.append(linha_pergunta)
                linha_pergunta = palavra + " "
        linhas_renderizadas.append(linha_pergunta)
        
        pos_y_pergunta = popup_rect.y + 50
        for linha in linhas_renderizadas:
            texto_render = fonte_texto.render(linha, True, COR_TEXTO)
            cx_pergunta = popup_rect.x + (popup_rect.width // 2) - (texto_render.get_width() // 2)
            tela.blit(texto_render, (cx_pergunta, pos_y_pergunta))
            pos_y_pergunta += 45
        
        para_y = pos_y_pergunta + 60 
        btn_largura = 850
        btn_x = popup_rect.x + (popup_rect.width // 2) - (btn_largura // 2)
        
        for i, opcao in enumerate(inseto_selecionado["opcoes"]):
            btn_rect = pygame.Rect(btn_x, para_y, btn_largura, 90)
            if desenhar_botao(tela, btn_rect, opcao, fonte_pequena, posicao_mouse, clicou_acao):
                escolha_jogador = i
                estado_atual = ESTADO_RESULTADO
                # Zera a animação de texto para a tela de resultado!
                indice_letras_res = 0
                texto_res_atual = ""
                timer_texto_res = 0
                linha_pronta_res = False
            para_y += 120

    elif estado_atual == ESTADO_RESULTADO:
        desenhar_fundo_escurecido(tela, area_selecionada, insetos, imgs_insetos)
        
        if escolha_jogador == inseto_selecionado["resposta_correta"]:
            msg_titulo = t("res_correto") # <--- AGORA SIM!
            if inseto_selecionado["id"] not in insetos_resolvidos:
                msg_sub = f"Você ganhou +{inseto_selecionado['pontos']} Pontos."
                pontuacao_total += inseto_selecionado["pontos"]
                insetos_resolvidos.append(inseto_selecionado["id"])
                salvar_jogo() 
            else:
                msg_sub = "Você acertou novamente!"
            cor_msg = (40, 200, 40)
            explicacao_final = inseto_selecionado.get("explicacao", "Muito bem! Essa é a resposta exata baseada nas adaptações naturais.")
        else:
            msg_titulo = t("res_incorreto") # <--- AGORA SIM!
            resposta_certa_indice = inseto_selecionado["resposta_correta"]
            resposta_certa_texto = inseto_selecionado["opcoes"][resposta_certa_indice]
            msg_sub = f"A resposta correta era: {resposta_certa_texto}"
            cor_msg = (220, 40, 40)
            explicacao_final = inseto_selecionado.get("explicacao", "Lembre-se de sempre prestar atenção ao contexto ecológico!")
            
        # 1. Desenha o Título Grandão mais para baixo
        texto_res = fonte_gigante.render(msg_titulo, True, cor_msg)
        cx_res = (LARGURA // 2) - (texto_res.get_width() // 2)
        
        # Mudei a altura de 80 para 180, assim ele desce bastante na tela!
        desenhar_texto_sombreado(tela, msg_titulo, fonte_gigante, cor_msg, cx_res, 180) 
        
        # (As linhas que desenhavam o 'msg_sub' foram apagadas para sumir com o texto longo)
        
        # 2. Desenha a Caixa do Cauã explicando a resposta
        altura_caixa = 320
        margem = 50
        caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
        desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
        tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 35))
        
        texto_nome_guia = fonte_pequena.render("Cauã diz:", True, COR_BOTAO)
        tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
        
        # Lógica de digitação (Typewriter)
        if (pressionou_enter_acao or clicou_acao) and not linha_pronta_res:
            indice_letras_res = len(explicacao_final)
            texto_res_atual = explicacao_final
            linha_pronta_res = True
            pressionou_enter_acao = False
            clicou_acao = False
        
        if indice_letras_res < len(explicacao_final):
            timer_texto_res += 1
            if timer_texto_res > 1: 
                indice_letras_res += 1
                texto_res_atual = explicacao_final[:indice_letras_res]
                timer_texto_res = 0
        else:
            linha_pronta_res = True
            
        palavras_exp = texto_res_atual.split(' ')
        linha_exp = ""
        linhas_render = []
        for palavra in palavras_exp:
            teste_linha = linha_exp + palavra + " "
            if fonte_texto.size(teste_linha)[0] < caixa_rect.width - 250: 
                linha_exp = teste_linha
            else:
                linhas_render.append(linha_exp)
                linha_exp = palavra + " "
        linhas_render.append(linha_exp)
        
        for i, linha in enumerate(linhas_render):
            texto_render = fonte_texto.render(linha, True, COR_TEXTO)
            tela.blit(texto_render, (caixa_rect.x + 200, caixa_rect.y + 80 + (i * 40)))
        
        # Só mostra o botão de voltar quando o Cauã terminar de falar!
        if linha_pronta_res:
            btn_voltar = pygame.Rect(caixa_rect.right - 280, caixa_rect.bottom - 80, 240, 60)
            if desenhar_botao(tela, btn_voltar, "Continuar", fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                estado_atual = ESTADO_AREA
                inseto_selecionado["dados_prontos"] = False

    elif estado_atual == 12: # ESTADO_TUTORIAL_CATALOGO
        texto_titulo_cat = fonte_titulo.render(t("titulo_livro"), True, COR_TEXTO)
        
        if img_livro_aberto:
            tela.blit(img_livro_aberto, (0, 0))
        else:
            tela.fill((245, 235, 210)) 
            
        # O resto continua normal:
        cx_tit = (LARGURA // 2) - (texto_titulo_cat.get_width() // 2)
        tela.blit(texto_titulo_cat, (cx_tit, 40))
        
        colunas_max = 5 
        espaco_x, espaco_y = 280, 240
        largura_total_grid = colunas_max * espaco_x
        start_x = (LARGURA // 2) - (largura_total_grid // 2) + (espaco_x // 2)
        start_y = 180
        
        for i, ins in enumerate(insetos):
            linha = i // colunas_max
            coluna = i % colunas_max
            centro_x = start_x + (coluna * espaco_x)
            centro_y = start_y + (linha * espaco_y)
            tamanho_foto = 120
            rect_foto = pygame.Rect(centro_x - (tamanho_foto//2), centro_y - (tamanho_foto//2), tamanho_foto, tamanho_foto)
            
            img_catalogo = pygame.transform.smoothscale(imgs_insetos[ins["img_key"]], (tamanho_foto, tamanho_foto))
            
            if ins["id"] in insetos_resolvidos:
                tela.blit(img_catalogo, (rect_foto.x, rect_foto.y))
                texto_nome = fonte_pequena.render(ins["nome"], True, COR_TEXTO)
            else:
                mask = pygame.mask.from_surface(img_catalogo)
                silhueta = mask.to_surface(setcolor=COR_SILHUETA, unsetcolor=(0,0,0,0))
                tela.blit(silhueta, (rect_foto.x, rect_foto.y))
                texto_nome = fonte_pequena.render("???", True, COR_TEXTO)
                
            cx_nome = centro_x - (texto_nome.get_width() // 2)
            tela.blit(texto_nome, (cx_nome, centro_y + 70))

        # 2. Lógica do Timer e do Diálogo do Cauã
        # Conta 1 segundo (60 frames) em silêncio
        if timer_intro_catalogo < 30:
            timer_intro_catalogo += 1
        else:
            # Joga uma cortina preta bem levinha só para destacar a caixa do Cauã
            cortina = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
            cortina.fill((0, 0, 0, 100))
            tela.blit(cortina, (0, 0))

            altura_caixa = 260
            margem = 50
            caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
            desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
            tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 5))
            
            texto_nome_guia = fonte_pequena.render(t("caua_diz"), True, COR_BOTAO)
            tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
            
            texto_pagina_completo = t("tutorial_catalogo")[pagina_dialogo_catalogo]
            
            if (pressionou_enter_acao or clicou_acao) and not linha_pronta_catalogo:
                indice_letras_catalogo = len(texto_pagina_completo)
                texto_catalogo_atual = texto_pagina_completo
                linha_pronta_catalogo = True
                pressionou_enter_acao = False
                clicou_acao = False
            
            if indice_letras_catalogo < len(texto_pagina_completo):
                timer_texto_catalogo += 1
                if timer_texto_catalogo > 1: 
                    indice_letras_catalogo += 1
                    texto_catalogo_atual = texto_pagina_completo[:indice_letras_catalogo]
                    timer_texto_catalogo = 0
            else:
                linha_pronta_catalogo = True
                
            palavras = texto_catalogo_atual.split(' ')
            linha_atual = ""
            linhas = []
            for palavra in palavras:
                teste_linha = linha_atual + palavra + " "
                if fonte_texto.size(teste_linha)[0] < caixa_rect.width - 250: 
                    linha_atual = teste_linha
                else:
                    linhas.append(linha_atual)
                    linha_atual = palavra + " "
            linhas.append(linha_atual)
            
            for i, linha in enumerate(linhas):
                texto_render = fonte_texto.render(linha, True, COR_TEXTO)
                tela.blit(texto_render, (caixa_rect.x + 200, caixa_rect.y + 80 + (i * 45)))
                
            if linha_pronta_catalogo:
                eh_ultima_pagina = pagina_dialogo_catalogo == len(dialogos_catalogo) - 1
                txt_btn = t("btn_entendido") if eh_ultima_pagina else t("btn_continuar")
                btn_ok = pygame.Rect(caixa_rect.right - 220, caixa_rect.bottom - 80, 180, 60)
                
                if desenhar_botao(tela, btn_ok, txt_btn, fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                    if eh_ultima_pagina:
                        primeira_vez_catalogo = False 
                        salvar_jogo() # <-- Salva que você já viu o tutorial do Almanaque!
                        estado_atual = ESTADO_CATALOGO
                    else:
                        pagina_dialogo_catalogo += 1
                        indice_letras_catalogo = 0
                        texto_catalogo_atual = ""
                        linha_pronta_catalogo = False

    elif estado_atual == ESTADO_CATALOGO:

        texto_titulo_cat = fonte_titulo.render(t("titulo_livro"), True, COR_TEXTO)
        if img_livro_aberto:
            tela.blit(img_livro_aberto, (0, 0))
        else:
            tela.fill((245, 235, 210)) 
            
        cx_tit = (LARGURA // 2) - (texto_titulo_cat.get_width() // 2)
        tela.blit(texto_titulo_cat, (cx_tit, 40))
        
        colunas_max = 5 
        espaco_x, espaco_y = 280, 240
        largura_total_grid = colunas_max * espaco_x
        start_x = (LARGURA // 2) - (largura_total_grid // 2) + (espaco_x // 2)
        start_y = 180
        
        for i, ins in enumerate(insetos):
            linha = i // colunas_max
            coluna = i % colunas_max
            centro_x = start_x + (coluna * espaco_x)
            centro_y = start_y + (linha * espaco_y)
            tamanho_foto = 120
            rect_foto = pygame.Rect(centro_x - (tamanho_foto//2), centro_y - (tamanho_foto//2), tamanho_foto, tamanho_foto)
            
            img_catalogo = pygame.transform.smoothscale(imgs_insetos[ins["img_key"]], (tamanho_foto, tamanho_foto))
            
            if ins["id"] in insetos_resolvidos:
                tela.blit(img_catalogo, (rect_foto.x, rect_foto.y))
                # Puxa o nome em espanhol se o idioma for 1
                nome_exibir_cat = ins["nome_es"] if idioma_atual == 1 else ins["nome"]
                texto_nome = fonte_pequena.render(nome_exibir_cat, True, COR_TEXTO)
                
                # NOVO: Se clicar na foto do inseto, abre a Wikipédia dele!
                if clicou_acao and rect_foto.collidepoint(posicao_mouse):
                    inseto_selecionado = ins
                    estado_atual = 15 # Esse é o código da tela da Wiki!
            else:
                mask = pygame.mask.from_surface(img_catalogo)
                silhueta = mask.to_surface(setcolor=COR_SILHUETA, unsetcolor=(0,0,0,0))
                tela.blit(silhueta, (rect_foto.x, rect_foto.y))
                texto_nome = fonte_pequena.render("???", True, COR_TEXTO)
                
            cx_nome = centro_x - (texto_nome.get_width() // 2)
            tela.blit(texto_nome, (cx_nome, centro_y + 70))

        # ==========================================
        # NOVO: O DISCURSO FINAL DO CAUÃ
        # ==========================================
        # Se o jogador pegou todos os 14 insetos...
        if len(insetos_resolvidos) >= len(insetos): 
            if not viu_discurso_final:
                # Cortina dramática
                cortina = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
                cortina.fill((0, 0, 0, 150))
                tela.blit(cortina, (0, 0))

                altura_caixa = 260
                margem = 50
                caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
                desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
                tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 5))
                
                texto_nome_guia = fonte_pequena.render(t("caua_diz"), True, COR_BOTAO)
                tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
                
                texto_pagina_completo = t("discurso_final")[pagina_dialogo_final]
                
                if (pressionou_enter_acao or clicou_acao) and not linha_pronta_final:
                    indice_letras_final = len(texto_pagina_completo)
                    texto_final_atual = texto_pagina_completo
                    linha_pronta_final = True
                    pressionou_enter_acao = False
                    clicou_acao = False
                
                if indice_letras_final < len(texto_pagina_completo):
                    timer_texto_final += 1
                    if timer_texto_final > 1: 
                        indice_letras_final += 1
                        texto_final_atual = texto_pagina_completo[:indice_letras_final]
                        timer_texto_final = 0
                else:
                    linha_pronta_final = True
                    
                palavras = texto_final_atual.split(' ')
                linha_atual = ""
                pos_y_txt = caixa_rect.y + 80
                for palavra in palavras:
                    teste = linha_atual + palavra + " "
                    if fonte_texto.size(teste)[0] < caixa_rect.width - 250: 
                        linha_atual = teste
                    else:
                        tela.blit(fonte_texto.render(linha_atual, True, COR_TEXTO), (caixa_rect.x + 200, pos_y_txt))
                        pos_y_txt += 45
                        linha_atual = palavra + " "
                if linha_atual:
                    tela.blit(fonte_texto.render(linha_atual, True, COR_TEXTO), (caixa_rect.x + 200, pos_y_txt))
                    
                if linha_pronta_final:
                    eh_ultima = (pagina_dialogo_final == len(t("discurso_final")) - 1)
                    txt_btn = "Receber Certificado!" if eh_ultima else t("btn_continuar")
                    btn_ok = pygame.Rect(caixa_rect.right - 280, caixa_rect.bottom - 80, 240, 60)
                    
                    if desenhar_botao(tela, btn_ok, txt_btn, fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                        if eh_ultima:
                            viu_discurso_final = True
                            salvar_jogo()
                            estado_atual = ESTADO_VITORIA # Pula direto pro diploma bonitão!
                        else:
                            pagina_dialogo_final += 1
                            indice_letras_final = 0
                            texto_final_atual = ""
                            linha_pronta_final = False
            else:
                # O jogador já viu o discurso. Agora o botão fica lá em definitivo
                btn_certificado = pygame.Rect((LARGURA // 2) - 350, ALTURA - 95, 300, 65)
                if desenhar_botao(tela, btn_certificado, "Ver Certificado!", fonte_titulo, posicao_mouse, clicou_acao):
                    estado_atual = ESTADO_VITORIA

        # ==========================================
        # BOTÃO FECHAR PADRÃO
        # ==========================================
        # Só desenha o botão fechar normal se a caixa do discurso não estiver na frente
        if not (len(insetos_resolvidos) >= len(insetos) and not viu_discurso_final):
            btn_fechar = pygame.Rect((LARGURA // 2) + 50, ALTURA - 95, 300, 65)
            if desenhar_botao(tela, btn_fechar, t("btn_fechar_livro"), fonte_titulo, posicao_mouse, clicou_acao):
                estado_atual = ESTADO_MAPA

    elif estado_atual == 15: # ESTADO_WIKIPEDIA
        # Fundo escuro atrás da janela
        cortina = pygame.Surface((LARGURA, ALTURA))
        cortina.fill((30, 30, 30))
        cortina.set_alpha(200)
        tela.blit(cortina, (0, 0))

        # 1. A Janela da Wikipédia (Ficou um pouco mais larga e baixa)
        wiki_w, wiki_h = 1100, 680
        wiki_x = (LARGURA // 2) - (wiki_w // 2)
        wiki_y = (ALTURA // 2) - (wiki_h // 2)
        wiki_rect = pygame.Rect(wiki_x, wiki_y, wiki_w, wiki_h)
        desenhar_janela(tela, wiki_rect, COR_UI_FUNDO)

        # 2. Carrega a Foto Real (Agora centralizada na esquerda)
        caminho_foto = f"fotosReais/{inseto_selecionado['foto_real']}"
        try:
            img_real = pygame.image.load(caminho_foto).convert_alpha()
            # Deixamos a foto levemente maior (400x400)
            img_real = pygame.transform.smoothscale(img_real, (400, 400))
            
            # Moldura da foto
            pygame.draw.rect(tela, (200, 200, 200), (wiki_x + 45, wiki_y + 45, 410, 410))
            pygame.draw.rect(tela, (150, 150, 150), (wiki_x + 45, wiki_y + 45, 410, 410), width=4)
            tela.blit(img_real, (wiki_x + 50, wiki_y + 50))
        except:
            pygame.draw.rect(tela, (220, 220, 220), (wiki_x + 50, wiki_y + 50, 400, 400))

        # 3. Título Principal (Nome do Inseto)
        nome_exibir = inseto_selecionado["nome_es"] if idioma_atual == 1 else inseto_selecionado["nome"]
        texto_nome_render = fonte_titulo.render(nome_exibir, True, COR_TEXTO)
        tela.blit(texto_nome_render, (wiki_x + 490, wiki_y + 50))

        # 4. Nome Científico 
        txt_cientifico = fonte_pequena.render(f"{t('wiki_cientifico')} {inseto_selecionado['nome_cientifico']}", True, (100, 100, 100))
        tela.blit(txt_cientifico, (wiki_x + 490, wiki_y + 100))

        # ==========================================
        # 5. NOVO: ÍCONE DE SOM REAL (Substitui o botão de texto)
        # ==========================================
        if inseto_selecionado.get("som"):
            # Posiciona o ícone logo abaixo do nome científico
            btn_som_rect = pygame.Rect(wiki_x + 490, wiki_y + 140, 50, 50)
            
            if desenhar_botao_imagem(tela, img_icone_som_wiki, btn_som_rect, posicao_mouse, clicou_acao):
                try:
                    caminho_som = f"audiosReais/{inseto_selecionado['som']}"
                    som_real = pygame.mixer.Sound(caminho_som)
                    
                    # 1. Dá o play e guarda o 'canal' que o Pygame usou para esse som
                    canal_animal = som_real.play()
                    
                    # 2. Pausa a música de fundo se ela estiver ligada
                    if musica_ligada:
                        pygame.mixer.music.pause()
                        musica_pausada_pelo_animal = True
                        
                except Exception as e:
                    print(f"Erro ao tocar som real: {e}")
            
            # Escreve um textinho instrucional do lado do ícone
            txt_instrucao_som = fonte_pequena.render("Clique para ouvir!", True, (50, 150, 50))
            tela.blit(txt_instrucao_som, (wiki_x + 550, wiki_y + 155))

        # 6. Texto da Curiosidade (Espaçamento ajustado)
        info_exibir = inseto_selecionado.get("info_es", inseto_selecionado["info"]) if idioma_atual == 1 and not inseto_selecionado.get("dados_prontos", False) else inseto_selecionado["info"]
        
        # Aumentamos o limite da linha para 550 pixels (mais espaço para ler)
        pos_y_txt = wiki_y + 220 
        for linha_info in info_exibir:
            palavras = linha_info.split(' ')
            linha_atual = ""
            for palavra in palavras:
                teste = linha_atual + palavra + " "
                if fonte_pequena.size(teste)[0] < 550:
                    linha_atual = teste
                else:
                    tela.blit(fonte_pequena.render(linha_atual, True, COR_TEXTO), (wiki_x + 490, pos_y_txt))
                    pos_y_txt += 35
                    linha_atual = palavra + " "
            if linha_atual:
                tela.blit(fonte_pequena.render(linha_atual, True, COR_TEXTO), (wiki_x + 490, pos_y_txt))
                pos_y_txt += 35

        # 7. Botão de Vídeo (Agora centralizado com a foto)
        if inseto_selecionado.get("video"):
            btn_video = pygame.Rect(wiki_x + 50, wiki_y + 470, 400, 65)
            if desenhar_botao(tela, btn_video, t("wiki_video"), fonte_pequena, posicao_mouse, clicou_acao):
                caminho_vid = f"videosReais/{inseto_selecionado['video']}"
                tocar_video(caminho_vid, t("fechar_video")) 

        # 8. Botão Voltar (Centralizado no final da janela)
        btn_voltar_wiki = pygame.Rect(wiki_x + (wiki_w // 2) - 175, wiki_y + wiki_h - 100, 350, 70)
        if desenhar_botao(tela, btn_voltar_wiki, t("btn_voltar"), fonte_titulo, posicao_mouse, clicou_acao):
            estado_atual = ESTADO_CATALOGO

    elif estado_atual == 16: # ESTADO_TUTORIAL_WIKI
        # Desenha o livro no fundo e escurece a tela
        if img_livro_aberto:
            tela.blit(img_livro_aberto, (0, 0))
        cortina = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        cortina.fill((0, 0, 0, 150))
        tela.blit(cortina, (0, 0))

        # Desenha a caixa de texto do Cauã
        altura_caixa = 260
        margem = 50
        caixa_rect = pygame.Rect(margem, ALTURA - altura_caixa - margem, LARGURA - (margem * 2), altura_caixa)
        desenhar_janela(tela, caixa_rect, COR_UI_FUNDO)
        tela.blit(personagem_img, (caixa_rect.x + 30, caixa_rect.y + 5))
        
        # Título "Cauã diz:"
        texto_nome_guia = fonte_pequena.render(t("caua_diz"), True, COR_BOTAO)
        tela.blit(texto_nome_guia, (caixa_rect.x + 200, caixa_rect.y + 30))
        
        chaves_tut = ["wiki_tut_1", "wiki_tut_2", "wiki_tut_3", "wiki_tut_4"]
        texto_pagina_completo = t(chaves_tut[pagina_dialogo_wiki])
        
        # Pula a animação se clicar
        if (pressionou_enter_acao or clicou_acao) and not linha_pronta_wiki:
            indice_letras_wiki = len(texto_pagina_completo)
            texto_wiki_atual = texto_pagina_completo
            linha_pronta_wiki = True
            pressionou_enter_acao = False
            clicou_acao = False
        
        # Efeito de máquina de escrever
        if indice_letras_wiki < len(texto_pagina_completo):
            timer_texto_wiki += 1
            if timer_texto_wiki > 1: 
                indice_letras_wiki += 1
                texto_wiki_atual = texto_pagina_completo[:indice_letras_wiki]
                timer_texto_wiki = 0
        else:
            linha_pronta_wiki = True
            
        # Quebra de linha automática do texto
        palavras = texto_wiki_atual.split(' ')
        linha_atual = ""
        pos_y_txt = caixa_rect.y + 80
        for palavra in palavras:
            teste = linha_atual + palavra + " "
            if fonte_texto.size(teste)[0] < caixa_rect.width - 250: 
                linha_atual = teste
            else:
                tela.blit(fonte_texto.render(linha_atual, True, COR_TEXTO), (caixa_rect.x + 200, pos_y_txt))
                pos_y_txt += 45
                linha_atual = palavra + " "
        if linha_atual:
            tela.blit(fonte_texto.render(linha_atual, True, COR_TEXTO), (caixa_rect.x + 200, pos_y_txt))
            
        # Botão Continuar / Entendido
        if linha_pronta_wiki:
            eh_ultima = pagina_dialogo_wiki == len(dialogos_wiki) - 1
            txt_btn = t("btn_entendido") if eh_ultima else t("btn_continuar")
            btn_ok = pygame.Rect(caixa_rect.right - 220, caixa_rect.bottom - 80, 180, 60)
            
            if desenhar_botao(tela, btn_ok, txt_btn, fonte_pequena, posicao_mouse, clicou_acao) or pressionou_enter_acao:
                if eh_ultima:
                    primeira_vez_wiki = False # Desativa o tutorial pra sempre!
                    salvar_jogo() 
                    estado_atual = ESTADO_CATALOGO # Vai pro Almanaque!
                else:
                    pagina_dialogo_wiki += 1
                    indice_letras_wiki = 0
                    texto_wiki_atual = ""
                    linha_pronta_wiki = False

    elif estado_atual == ESTADO_VITORIA:
        # Pega o tempo do jogo em segundos para a animação
        tempo_animacao = pygame.time.get_ticks() / 1000
        
        atualizar_particulas()
        desenhar_fundo_certificado(tela, tempo_animacao)
        
        # --- O SEU CERTIFICADO ---
        cert_width, cert_height = 920, 480
        cert_x = (LARGURA - cert_width) // 2
        cert_y = (ALTURA // 2) - (cert_height // 2) - 40 # Subi um pouco para caber o botão embaixo
        
        # Sombra Grande
        shadow_surface = pygame.Surface((cert_width + 40, cert_height + 40), pygame.SRCALPHA)
        pygame.draw.rect(shadow_surface, (0, 0, 0, 100), shadow_surface.get_rect(), border_radius=8)
        tela.blit(shadow_surface, (cert_x - 10, cert_y + 15))
        
        # Bordas e Papel
        pygame.draw.rect(tela, COR_CERT_GOLD, (cert_x - 15, cert_y - 15, cert_width + 30, cert_height + 30))
        pygame.draw.rect(tela, COR_CERT_LIGHT_GOLD, (cert_x - 7, cert_y - 7, cert_width + 14, cert_height + 14))
        pygame.draw.rect(tela, COR_CERT_PAPER, (cert_x, cert_y, cert_width, cert_height))
        pygame.draw.rect(tela, COR_CERT_DARK_GRAY, (cert_x + 10, cert_y + 10, cert_width - 20, cert_height - 20), 2)
        
        # Linhas Ornamentais
        line_y = cert_y + 95
        pygame.draw.line(tela, COR_CERT_GOLD, (cert_x + 160, line_y), (cert_x + cert_width - 160, line_y), 2)
        pygame.draw.circle(tela, COR_CERT_GOLD, (cert_x + cert_width // 2, line_y), 7)
        
        # Textos com Tradução!
        txt_titulo_dip = "CERTIFICADO DE CONCLUSÃO" if idioma_atual == 0 else "CERTIFICADO DE FINALIZACIÓN"
        desenhar_texto_central(tela, txt_titulo_dip, fonte_cert_titulo, (20, 20, 20), cert_y + 65)
        
        # Nome do Jogador Pulsante
        glow_value = int(220 + math.sin(tempo_animacao * 2) * 35)
        # Removemos o .upper() para respeitar as maiúsculas e minúsculas exatas que você digitou
        desenhar_texto_central(tela, nome_jogador, fonte_cert_nome, (35, 45, glow_value), cert_y + 155)
        
        txt_cargo = "Título Concedido" if idioma_atual == 0 else "Título Otorgado"
        desenhar_texto_central(tela, f"{txt_cargo}: {t('titulo_4')}", fonte_cert_sub, COR_CERT_DARK_GRAY, cert_y + 215)
        
        msg_1 = "Por catalogar com sucesso a biodiversidade" if idioma_atual == 0 else "Por catalogar con éxito la biodiversidad"
        msg_2 = "do Projeto ZooMind!" if idioma_atual == 0 else "del Proyecto ZooMind!"
        desenhar_texto_central(tela, msg_1, fonte_cert_texto, (20, 20, 20), cert_y + 295)
        desenhar_texto_central(tela, msg_2, fonte_cert_texto, (20, 20, 20), cert_y + 330)
        
        pygame.draw.line(tela, (190, 190, 175), (cert_x + 250, cert_y + 375), (cert_x + cert_width - 250, cert_y + 375), 1)
        desenhar_texto_central(tela, t("cred_ifam"), fonte_cert_inst, (90, 90, 90), cert_y + 415)
        
        # Selos Decorativos
        for sx in [cert_x + 85, cert_x + cert_width - 85]:
            sy = cert_y + cert_height - 75
            pygame.draw.circle(tela, COR_CERT_GOLD, (sx, sy), 28)
            pygame.draw.circle(tela, COR_CERT_PAPER, (sx, sy), 20)
            pygame.draw.circle(tela, COR_CERT_DARK_GOLD, (sx, sy), 12)
            
        # O Botão usando o sistema padrão do seu jogo para manter os cliques e sons corretos
        btn_voltar_dip = pygame.Rect((LARGURA // 2) - 150, cert_y + cert_height + 30, 300, 60)
        if desenhar_botao(tela, btn_voltar_dip, t("btn_voltar"), fonte_titulo, posicao_mouse, clicou_acao):
            estado_atual = ESTADO_CATALOGO

    if estado_atual in [ESTADO_MAPA, ESTADO_AREA, ESTADO_TUTORIAL_MAPA]:
        # --- NOVO: SISTEMA DE CARGOS POR PONTOS ---
        if pontuacao_total < 80: 
            cargo = t("titulo_1")
        elif pontuacao_total < 180: 
            cargo = t("titulo_2")
        elif pontuacao_total < 280: 
            cargo = t("titulo_3")
        else: 
            cargo = t("titulo_4")
            
        # O novo texto junta o Cargo, o Nome e os Pontos de um jeito mais limpo!
        # Usamos o t("hud_pontos").lower() para puxar direto do seu dicionário e deixar em letras minúsculas!
        texto_hud = f"{cargo} {nome_jogador} | {t('hud_pontos')}: {pontuacao_total}"
        texto_pontos = fonte_titulo.render(texto_hud, True, (255, 255, 255))
        
        hud_largura = texto_pontos.get_width() + 40
        hud_x = (LARGURA // 2) - (hud_largura // 2)
        hud_rect = pygame.Rect(hud_x, 30, hud_largura, 65)
        
        desenhar_janela(tela, hud_rect, COR_FUNDO_HUD)
        cx_pontos = hud_rect.x + (hud_rect.width // 2) - (texto_pontos.get_width() // 2)
        cy_pontos = hud_rect.y + (hud_rect.height // 2) - (texto_pontos.get_height() // 2)
        tela.blit(texto_pontos, (cx_pontos, cy_pontos))
        
        if estado_atual in [ESTADO_MAPA, ESTADO_TUTORIAL_MAPA]:
            # Botão Livro Ilustrado
            # ==========================================
            # NOVO BOTÃO DO LIVRO ILUSTRADO (COM IMAGEM)
            # ==========================================
            ativo_cat = (estado_atual in [ESTADO_MAPA, ESTADO_CATALOGO, 12, 15, 16])
            btn_catalogo_rect = pygame.Rect(LARGURA - 110, 15, 90, 90)
            
            if img_livro_fechado and ativo_cat:
                # Efeito Hover: Aumenta o livro se o mouse passar por cima!
                if btn_catalogo_rect.collidepoint(posicao_mouse):
                    img_hover = pygame.transform.smoothscale(img_livro_fechado, (105, 105))
                    tela.blit(img_hover, (LARGURA - 117, 7))
                else:
                    tela.blit(img_livro_fechado, (btn_catalogo_rect.x, btn_catalogo_rect.y))
                    
            # Lógica de clique do livro
            if clicou_acao and btn_catalogo_rect.collidepoint(posicao_mouse) and ativo_cat:
                if estado_atual == ESTADO_MAPA:
                    if primeira_vez_catalogo:
                        timer_intro_catalogo = 0
                        estado_atual = 12 
                    elif len(insetos_resolvidos) > 0 and primeira_vez_wiki:
                        estado_atual = 16 
                    else:
                        estado_atual = ESTADO_CATALOGO

    # ==========================================
    # BOTÃO E TELA DE CONFIGURAÇÕES GLOBAIS
    # ==========================================
    mostrar_btn_config = False
    pos_config_x = LARGURA - 90
    pos_config_y = ALTURA - 90

    # Lógica de ONDE o botão vai aparecer
    if estado_atual in [ESTADO_MENU, ESTADO_NOME]:
        mostrar_btn_config = True
        pos_config_x = (LARGURA // 2) - 35  # Centro da tela
        pos_config_y = ALTURA - 90
    elif estado_atual in [ESTADO_MAPA, ESTADO_AREA, ESTADO_INFO, ESTADO_QUIZ, ESTADO_RESULTADO]:
        mostrar_btn_config = True
        pos_config_x = LARGURA - 90         # Canto inferior direito
        pos_config_y = ALTURA - 90

    # Desenha o botão da engrenagem se ele tiver que aparecer
    if mostrar_btn_config and not fade_ativo:
        if desenhar_botao_imagem(tela, img_botao_config, pygame.Rect(pos_config_x, pos_config_y, 70, 70), posicao_mouse, clicou):
            menu_config_aberto = not menu_config_aberto
            
    if menu_config_aberto:
        cortina_escura = pygame.Surface((LARGURA, ALTURA), pygame.SRCALPHA)
        cortina_escura.fill((0, 0, 0, 180))
        tela.blit(cortina_escura, (0, 0))
        
        painel_w, painel_h = 900, 680
        painel_x = (LARGURA // 2) - (painel_w // 2)
        painel_y = (ALTURA // 2) - (painel_h // 2)
        
        if img_config_fundo:
            # Estica a imagem de fundo para o tamanho novo
            img_fundo_maior = pygame.transform.smoothscale(img_config_fundo, (painel_w, painel_h))
            tela.blit(img_fundo_maior, (painel_x, painel_y))
            
        if not mostrando_creditos: 
            cx_tit_cfg = painel_x + (painel_w // 2) - (fonte_titulo.size(t("titulo_config"))[0] // 2)
            desenhar_texto_sombreado(tela, t("titulo_config"), fonte_titulo, (255, 255, 255), cx_tit_cfg, painel_y + 40)

        # 1. LINHA DO IDIOMA (O código antigo continua daqui pra baixo...)
        btn_lang_w = 260
        btn_lang_x = painel_x + (painel_w // 2) - (btn_lang_w // 2)
        btn_lang_y = painel_y + 140 
        
        rect_seta_esq = pygame.Rect(btn_lang_x - 70, btn_lang_y, 60, 60)
        if desenhar_botao_imagem(tela, img_seta_esq, rect_seta_esq, posicao_mouse, clicou):
            idioma_atual = (idioma_atual - 1) % len(idiomas) 
            for ins in insetos: ins["dados_prontos"] = False # <--- APAGA A MEMÓRIA!
            salvar_jogo()
            
        # Fundo de Madeira ESTÁTICO (sem interação com o mouse)
        if img_botao_ui:
            img_madeira_lang = pygame.transform.smoothscale(img_botao_ui, (btn_lang_w, 60))
            tela.blit(img_madeira_lang, (btn_lang_x, btn_lang_y))
        else:
            pygame.draw.rect(tela, (139, 69, 19), (btn_lang_x, btn_lang_y, btn_lang_w, 60), border_radius=10)

        # Texto do idioma em cima da madeira
        texto_idioma = fonte_pequena.render(idiomas[idioma_atual], True, (255, 255, 255))
        cx_idioma = btn_lang_x + (btn_lang_w // 2) - (texto_idioma.get_width() // 2)
        cy_idioma = btn_lang_y + (60 // 2) - (texto_idioma.get_height() // 2)
        sombra_idioma = fonte_pequena.render(idiomas[idioma_atual], True, (0, 0, 0))
        tela.blit(sombra_idioma, (cx_idioma + 2, cy_idioma + 2))
        tela.blit(texto_idioma, (cx_idioma, cy_idioma))
        
        rect_seta_dir = pygame.Rect(btn_lang_x + btn_lang_w + 10, btn_lang_y, 60, 60)
        if desenhar_botao_imagem(tela, img_seta_dir, rect_seta_dir, posicao_mouse, clicou):
            idioma_atual = (idioma_atual + 1) % len(idiomas) 
            for ins in insetos: ins["dados_prontos"] = False # <--- APAGA A MEMÓRIA!
            salvar_jogo()
        
        # ==========================================
        # 2. LINHA DA MÚSICA (Antigo Som)
        # ==========================================
        texto_musica_str = t("cfg_musica_off") if musica_ligada else t("cfg_musica_on")
        texto_musica = fonte_titulo.render(texto_musica_str, True, (255, 255, 255))
        sombra_musica = fonte_titulo.render(texto_musica_str, True, COR_SOMBRA)
        
        largura_texto_m = texto_musica.get_width()
        largura_icone = 70
        espaco_entre = 20
        largura_total_m = largura_texto_m + espaco_entre + largura_icone
        
        start_x_m = painel_x + (painel_w // 2) - (largura_total_m // 2)
        musica_y = painel_y + 240
        
        tela.blit(sombra_musica, (start_x_m + 2, musica_y + 17))
        tela.blit(texto_musica, (start_x_m, musica_y + 15)) 
        
        btn_musica = pygame.Rect(start_x_m + largura_texto_m + espaco_entre, musica_y, largura_icone, largura_icone)
        img_musica_atual = img_som_on if musica_ligada else img_som_off
        
        if desenhar_botao_imagem(tela, img_musica_atual, btn_musica, posicao_mouse, clicou):
            musica_ligada = not musica_ligada
            salvar_jogo()
            
            if musica_ligada:
                # Como a música já está "engatilhada" no fundo, isso aqui vai soltar ela na hora!
                pygame.mixer.music.unpause()
            else:
                pygame.mixer.music.pause()
            
        # ==========================================
        # 3. LINHA DOS EFEITOS SONOROS (Novo)
        # ==========================================
        texto_efeitos_str = t("cfg_efeitos_off") if efeitos_ligados else t("cfg_efeitos_on")
        texto_efeitos = fonte_titulo.render(texto_efeitos_str, True, (255, 255, 255))
        sombra_efeitos = fonte_titulo.render(texto_efeitos_str, True, COR_SOMBRA)
        
        largura_texto_e = texto_efeitos.get_width()
        largura_total_e = largura_texto_e + espaco_entre + largura_icone
        
        start_x_e = painel_x + (painel_w // 2) - (largura_total_e // 2)
        efeitos_y = painel_y + 340 # <--- 100 pixels mais para baixo
        
        tela.blit(sombra_efeitos, (start_x_e + 2, efeitos_y + 17))
        tela.blit(texto_efeitos, (start_x_e, efeitos_y + 15)) 
        
        btn_efeitos = pygame.Rect(start_x_e + largura_texto_e + espaco_entre, efeitos_y, largura_icone, largura_icone)
        img_efeitos_atual = img_som_on if efeitos_ligados else img_som_off
        
        if desenhar_botao_imagem(tela, img_efeitos_atual, btn_efeitos, posicao_mouse, clicou):
            efeitos_ligados = not efeitos_ligados
            salvar_jogo()
            if som_natureza:
                if efeitos_ligados:
                    som_natureza.play(loops=-1)
                else:
                    som_natureza.stop()
             
        
        # ==========================================
        # 4. BOTÕES DA PARTE INFERIOR (Deslocados para baixo)
        # ==========================================
        btn_creditos = pygame.Rect(painel_x + (painel_w // 2) - 175, painel_y + 450, 350, 65)
        if desenhar_botao(tela, btn_creditos, t("cfg_creditos"), fonte_titulo, posicao_mouse, clicou):
            mostrando_creditos = True 
        
        btn_voltar_cfg = pygame.Rect(painel_x + (painel_w // 2) - 175, painel_y + 540, 350, 65)
        if desenhar_botao(tela, btn_voltar_cfg, t("btn_voltar"), fonte_titulo, posicao_mouse, clicou):
            menu_config_aberto = False

        # ==========================================
        # TELA DE CRÉDITOS (Abre por cima do Menu)
        # ==========================================
        if mostrando_creditos:
            cred_w, cred_h = 900, 680
            cred_x = (LARGURA // 2) - (cred_w // 2)
            cred_y = (ALTURA // 2) - (cred_h // 2)
            
            if img_config_fundo:
                img_creditos_fundo = pygame.transform.smoothscale(img_config_fundo, (cred_w, cred_h))
                tela.blit(img_creditos_fundo, (cred_x, cred_y))
            else:
                creditos_rect = pygame.Rect(cred_x, cred_y, cred_w, cred_h)
                desenhar_janela(tela, creditos_rect, COR_UI_FUNDO)

        
            
            # Título principal em BRANCO
            titulo_cred = fonte_titulo.render(t("cfg_creditos"), True, (255, 255, 255))
            cx_tit = cred_x + (cred_w // 2) - (titulo_cred.get_width() // 2)
            tela.blit(titulo_cred, (cx_tit, cred_y + 35))
            
            # Lista atualizada com quebra de linha no IFAM
            # Lista atualizada usando o sistema de tradução t()
            linhas_creditos = [
                ("ZooMind", "titulo"),
                (t("cred_ifam"), "sub"),
                (t("cred_campus"), "sub"),
                ("", "espaco"),
                (t("cred_orientador").split(":")[0], "cargo"),
                ("Prof. Thiago Batista Moreira", "nome"),
                ("", "espaco_pequeno"),
                (t("cred_angie").split(":")[0], "cargo"),
                ("Angie Lisset Quiñones Montenegro", "nome"),
                ("", "espaco_pequeno"),
                (t("cred_gabriel").split(":")[0], "cargo"),
                ("Juan Gabriel Ramirez Gonçalves", "nome"),
                ("", "espaco_pequeno"),
                ("Versão de Inteligência Artificial", "cargo"), 
                ("gemini-3.6-flash", "nome")
            ]
            
            # Começa um pouquinho mais em cima para caber o espaçamento novo
            cy_cred = cred_y + 115
            
            # Paleta de Cores Atualizada
            COR_TITULO = (80, 40, 0)    # Marrom Destaque (Apenas para o "ZooMind")
            COR_CARGO = (255, 255, 255) # Branco Puro (Para os subtítulos/cargos)
            COR_NOME = (20, 20, 20)     # Quase Preto (Para IFAM e Nomes)
            
            for texto, tipo in linhas_creditos:
                # Sistema de organização MAIS ESPALHADO
                if tipo == "espaco":
                    cy_cred += 35
                    continue
                elif tipo == "espaco_pequeno":
                    cy_cred += 18
                    continue
                    
                # Aplica as novas cores
                if tipo == "titulo":
                    txt_render = fonte_titulo.render(texto, True, COR_TITULO)
                elif tipo == "sub":
                    txt_render = fonte_pequena.render(texto, True, COR_NOME)
                elif tipo == "cargo":
                    txt_render = fonte_pequena.render(texto, True, COR_CARGO)
                else: # nome
                    txt_render = fonte_texto.render(texto, True, COR_NOME)
                    
                cx_txt = cred_x + (cred_w // 2) - (txt_render.get_width() // 2)
                
                # Desenha o texto puro
                tela.blit(txt_render, (cx_txt, cy_cred))
                
                # Aumentei todos os pulos de linha para espalhar bem o texto!
                if tipo == "titulo": cy_cred += 45
                elif tipo == "sub": cy_cred += 28
                elif tipo == "cargo": cy_cred += 25
                elif tipo == "nome": cy_cred += 35
                
            # Botão de Voltar posicionado lá embaixo
            btn_fechar_cred = pygame.Rect(cred_x + (cred_w // 2) - 150, cred_y + cred_h - 100, 300, 65)
            if desenhar_botao(tela, btn_fechar_cred, t("btn_voltar"), fonte_titulo, posicao_mouse, clicou):
                mostrando_creditos = False

    

    if fade_ativo:
        if fade_sentido == "OUT":
            fade_alpha += duracao_fade 
            if fade_alpha >= 255:
                fade_alpha = 255
                fade_sentido = "IN"
                estado_atual = estado_destino_fade
        elif fade_sentido == "IN":
            fade_alpha -= duracao_fade 
            if fade_alpha <= 0:
                fade_alpha = 0
                fade_ativo = False 
                
        cortina = pygame.Surface((LARGURA, ALTURA))
        cortina.fill((0, 0, 0))
        cortina.set_alpha(fade_alpha)
        tela.blit(cortina, (0, 0))

    # ==========================================
    # RETORNO DA MÚSICA APÓS O SOM DO ANIMAL
    # ==========================================
    if musica_pausada_pelo_animal and canal_animal:
        # get_busy() retorna False no exato milissegundo que o som do inseto acaba
        if not canal_animal.get_busy(): 
            if musica_ligada:
                pygame.mixer.music.unpause()
            musica_pausada_pelo_animal = False

    pygame.display.flip()
    clock.tick(60)