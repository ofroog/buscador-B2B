from ddgs import DDGS
import requests
from bs4 import BeautifulSoup
import mysql.connector
from datetime import datetime
from calcular_score import calcular_score  # seu cálculo de score

# Palavras que indicam que a página é de fornecedor
indicadores = [
     # Termos gerais de atacado/revenda
    "atacado", "no atacado", "venda no atacado", "comprar no atacado", "revenda", "revender", "revenda oficial",
    "revenda autorizada", "revenda exclusiva", "pedido mínimo", "mínimo de compra", "compra mínima",
    
    # Identificação B2B / institucional
    "cnpj", "compra com cnpj", "cadastro de lojista", "exclusivo para lojistas", "área do lojista",
    "portal do lojista", "revendedor autorizado", "seja um revendedor", "quero revender", "quero ser lojista",
    "representante comercial", "parceiros comerciais", "cadastro para revenda", "cadastre-se para revender",
    
    # Termos de fornecimento
    "fornecedor", "fornecedores", "distribuidor", "distribuidora", "distribuição", "importador", "importadora",
    "fabricante", "fabricação própria", "produtos de fábrica", "direto da fábrica", "direto da indústria",
    "preço de fábrica", "venda direta da fábrica", "industrial", "indústria", "linha industrial",
    
    # Termos de atacarejo / mercados grandes
    "atacarejo", "centro de distribuição", "atacado e varejo", "cash and carry", "centro logístico",
    
    # Termos comuns em catálogos
    "catálogo", "catálogo digital", "linha completa", "portfólio de produtos", "solicite o catálogo",
    "envio de catálogo", "baixe nosso catálogo",
    
    # Termos de negociação
    "formas de pagamento", "prazo para lojistas", "preço para lojistas", "negociação para cnpj",
    "parcelamento para lojistas", "compra para revenda",
    
    # Termos específicos para e-commerce B2B
    "marketplace b2b", "plataforma b2b", "login lojista", "painel do revendedor", "acesso lojista",
    "exclusivo para cnpj", "somente lojistas", "restrito para lojistas", "restrito para empresas",
    
    # Termos por segmento (exemplo relógios, moda etc)
    "revenda relógios", "revenda roupas", "revenda calçados", "revenda cosméticos", "revenda perfumes",
    "revenda maquiagem", "revenda bijuterias", "revenda semi joias", "revenda acessórios",
    
    # Indicadores extras úteis
    "pedido por whatsapp", "catálogo por whatsapp", "pedidos pelo whatsapp", "distribuidor oficial",
    "linha atacado", "produtos para revenda", "negócio próprio", "seja parceiro", "seja distribuidor",
    "representação comercial", "venda por consignação", "dropshipping nacional", "dropshipping para loja"
]

# Sites a evitar
dominios_ruins = ["youtube", "pinterest", "blogspot", "medium", "mercadolivre", "nuvemshop", "revistapegn", "linkedin"]

# Seu dicionário segmentos e palavras-chave, do seu crawler:
segmentos_palavras = {
    "Roupas": [
        "roupas no atacado", "calcinha no atacado", "camiseta direto da fábrica",
        "shorts atacado", "jeans no atacado", "vestido revenda", "moda feminina atacado",
        "moda masculina direto da fábrica", "uniforme escolar atacado", "moda plus size atacado",
        "blusas atacado", "roupas infantis direto da fábrica", "pijamas no atacado"
    ],
    "Calçados": [
        "calçados no atacado", "sapatos direto da fábrica", "chinelo para revenda",
        "sandálias atacado", "tênis fábrica", "sapatilhas atacado", "botas para lojistas",
        "calçados infantis atacado", "sapatos femininos no atacado"
    ],
    "Cosméticos e Beleza": [
        "cosméticos atacado", "maquiagem para revenda", "perfumes direto da fábrica",
        "produtos de beleza no atacado", "hidratantes revenda", "shampoo e condicionador atacado",
        "kit maquiagem atacado", "esmaltes para revenda", "cosméticos naturais atacado"
    ],
    "Alimentos e Bebidas": [
        "alimentos no atacado", "bebidas para revenda", "doces direto da fábrica",
        "mercearia atacado", "snacks para lojistas", "cesta básica atacado",
        "produtos congelados atacado", "queijos direto da fábrica", "refrigerantes atacado",
        "vinhos no atacado", "açúcar e café atacado"
    ],
    "Brinquedos": [
        "brinquedos no atacado", "loja de brinquedos direto da fábrica", "bonecas para revenda",
        "carrinhos atacado", "brinquedos educativos fábrica", "jogos e brinquedos atacado",
        "pelúcias direto da fábrica", "kits brinquedo revenda"
    ],
    "Eletrônicos": [
        "eletrônicos no atacado", "celulares para revenda", "smartphone fábrica",
        "notebooks atacado", "carregador direto da fábrica", "fone de ouvido atacado",
        "eletrônicos para loja", "acessórios eletrônicos atacado"
    ],
    "Construção e Reforma": [
        "materiais de construção atacado", "cimento direto da fábrica", "tijolo para revenda",
        "pisos e revestimentos atacado", "telhas no atacado", "tintas para revenda",
        "ferramentas atacado", "acabamentos construção atacado"
    ],
    "Móveis e Decoração": [
        "móveis atacado", "mesa e cadeira direto da fábrica", "sofá para revenda",
        "camas no atacado", "estantes fábrica", "decoração para lojas", "móveis planejados atacado"
    ],
    "Automotivo": [
        "peças automotivas atacado", "óleo e lubrificante direto da fábrica", "baterias para revenda",
        "acessórios carro atacado", "peças para moto atacado", "farol e lanternas atacado",
        "autopeças revenda"
    ],
    "Informática": [
        "produtos de informática atacado", "notebook direto da fábrica", "mouse e teclado atacado",
        "roteadores no atacado", "hardware para revenda", "acessórios de informática atacado"
    ],
    "Saúde e Médicos": [
        "produtos hospitalares atacado", "equipamentos médicos fábrica", "luvas descartáveis atacado",
        "máscaras hospitalares atacado", "medicamentos para revenda", "material odontológico atacado"
    ],
    "Papelaria e Escritório": [
        "material escolar no atacado", "canetas e lápis para revenda", "papelaria direto da fábrica",
        "cadernos atacado", "materiais de escritório atacado", "produtos papelaria para lojistas"
    ],
    "Agronegócio": [
        "sementes e fertilizantes atacado", "defensivos agrícolas direto da fábrica", "ração para revenda",
        "produtos para agropecuária atacado", "insumos agrícolas fábrica", "máquinas agrícolas atacado"
    ],
    "Atacado Geral": [
        "fornecedores no atacado", "distribuidores direto da fábrica", "revenda de produtos",
        "produtos para lojistas", "empresas que vendem no atacado", "sites de atacado confiáveis"
    ],
    # ... (adicione os outros segmentos aqui)
    "Outro": []
}

# 🔁 Gera categorias com palavras-chave + sufixos para buscas
def gerar_categorias_automaticamente(segmentos_palavras):
    categorias = []
    sufixos = [ "atacado",
    "revenda",
    "direto da fábrica",
    "distribuidor",
    "fornecedor",
    "para revenda",
    "venda no atacado",
    "compra no atacado",
    "direto do fabricante",
    "preço de fábrica",
    "lojista",
    "distribuidora",
    "venda por atacado",
    "importador",
    "representante comercial"]
    for palavras in segmentos_palavras.values():
        for palavra in palavras:
            for sufixo in sufixos:
                categorias.append(f"{palavra} {sufixo}")
    return list(set(categorias))  # remove duplicatas



def detectar_segmento(texto):
    texto = texto.lower()
    for segmento, palavras in segmentos_palavras.items():
        for palavra in palavras:
            if palavra in texto:
                return segmento
    return "Outro"

def pagina_parece_fornecedor(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, timeout=10, headers=headers)
        soup = BeautifulSoup(r.text, "html.parser")
        texto = soup.get_text().lower()
        return any(palavra in texto for palavra in indicadores)
    except Exception:
        return False

def extrair_dados(url):
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, timeout=10, headers=headers)
        soup = BeautifulSoup(r.text, "html.parser")
        
        title = soup.title.string.strip() if soup.title else ""
        descricao = ""
        desc_tag = soup.find("meta", attrs={"name": "description"})
        if desc_tag and desc_tag.get("content"):
            descricao = desc_tag["content"].strip()
        
        email = None
        telefone = None
        
        # Procura mailto:
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith("mailto:"):
                email = href[7:].strip()
            if href.startswith("tel:"):
                telefone = href[4:].strip()

        score = calcular_score(title, descricao, email or "", telefone or "")
        texto_busca = " ".join(filter(None, [title, descricao, email or "", telefone or ""]))
        segmento = detectar_segmento(texto_busca)

        return {
            "nome": title,
            "url": url,
            "descricao": descricao,
            "email": email,
            "telefone": telefone,
            "score": score,
            "data_captura": datetime.now(),
            "segmento": segmento
        }
    except Exception as e:
        print(f"Erro ao extrair dados de {url}: {e}")
        return None

def salvar_no_banco(cursor, dados):
    sql = """
        INSERT INTO fornecedores (nome, url, descricao, email, telefone, score, data_captura, segmento)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            nome=VALUES(nome),
            descricao=VALUES(descricao),
            email=VALUES(email),
            telefone=VALUES(telefone),
            score=VALUES(score),
            data_captura=VALUES(data_captura),
            segmento=VALUES(segmento)
    """
    cursor.execute(sql, (
        dados["nome"],
        dados["url"],
        dados["descricao"],
        dados["email"],
        dados["telefone"],
        dados["score"],
        dados["data_captura"],
        dados["segmento"]
    ))

def buscar_fornecedores(categoria, limite=1000):
    query = f"fornecedores de {categoria} no atacado site"
    links_finais = []

    conn = mysql.connector.connect(
           host='database-1.cxokae4ignzv.sa-east-1.rds.amazonaws.com',
        port=3306,  
        user='admin',  
        password='Roogempresaadminroog1',
        database='newschema'  
    )
    cursor = conn.cursor()

    with DDGS() as ddgs:
        print(f"🔍 Buscando fornecedores de {categoria}...")
        resultados = [r["href"] for r in ddgs.text(query, max_results=limite)]

        for url in resultados:
            if any(d in url for d in dominios_ruins):
                continue
            if pagina_parece_fornecedor(url):
                dados = extrair_dados(url)
                if dados:
                    try:
                        salvar_no_banco(cursor, dados)
                        conn.commit()
                        links_finais.append(url)
                    except Exception as e:
                        print(f"Erro ao salvar {url} no banco: {e}")
    
    cursor.close()
    conn.close()

    print(f"\n✅ Links de fornecedores reais para '{categoria}':\n")
    for link in links_finais:
        print(link)

    return links_finais


# Uso exemplo:
categorias =  gerar_categorias_automaticamente(segmentos_palavras)

for categoria in categorias:
    buscar_fornecedores(categoria)
    print("-" * 50)

