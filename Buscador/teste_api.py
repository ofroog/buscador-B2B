from flask import Flask, request, jsonify, send_from_directory
import mysql.connector
from urllib.parse import urlparse
from collections import defaultdict



app = Flask(__name__)

def get_db_connection():
    return mysql.connector.connect(
      host='localhost',
        port=3306,
        user='root',
        password='root',
        database='buscador'
    )
segmentos_palavras = {
            "Roupas": [
                "roupa", "vestuário", "moda", "jeans", "calça", "camisa", "t-shirt", "shorts", "blusa", "casaco", "jaqueta",
                "vestido", "saia", "calcinha", "cueca", "meia", "uniforme", "terno", "camiseta"
            ],
            "Calçados": [
                "calçado", "sapato", "tênis", "botas", "chinelo", "sandália", "mocassim", "bota", "sapatilha"
            ],
            "Eletrônicos": [
                "eletrônico", "smartphone", "celular", "notebook", "tablet", "tv", "televisor", "áudio", "fone", "carregador",
                "bateria", "computador", "hardware", "gadget"
            ],
            "Alimentos": [
                "alimento", "comida", "bebida", "restaurante", "mercearia", "laticínio", "frios", "congelado", "orgânico",
                "cereal", "farinha", "suco", "café", "chá", "bebida alcoólica"
            ],
            "Construção": [
                "construção", "cimento", "tijolo", "ferramenta", "telha", "madeira", "piso"
            ],
            "Móveis": [
                "móvel", "mesa", "cadeira", "sofá", "cama", "armário", "estante", "decoração", "escritório", "marcenaria"
            ],
            "Beleza e Cosméticos": [
                "beleza", "cosmético", "maquiagem", "creme", "perfume", "shampoo", "hidratante", "esmalte", "cabelo",
                "barbearia", "estética"
            ],
            "Automotivo": [
                "automotivo", "carro", "moto", "peça", "pneu", "óleo", "bateria", "acessório", "motor", "reparo"
            ],
            "Atacado Geral": [
                "atacado", "distribuidor", "importador", "revenda", "fornecedor", "comércio", "varejo"
            ],
            "Informática": [
                "software", "hardware", "computador", "notebook", "impressora", "mouse", "teclado", "monitor", "rede",
                "servidor"
            ],
            "Saúde e Equipamentos Médicos": [
                "saúde", "hospital", "equipamento médico", "medicamento", "laboratório", "enfermagem", "óptico"
            ],
            "Agronegócio": [
                "agronegócio", "agricultura", "pecuária", "sementes", "fertilizante", "maquinário agrícola"
            ],
            "Papelaria e Escritório": [
                "papelaria", "escritório", "material escolar", "caneta", "papel", "caderno", "impressora"
            ],
            "Outro": []
        }

























@app.route('/search', methods=['GET'])
def search():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify({'error': 'Parâmetro q é obrigatório'}), 400

    try:
        page = int(request.args.get('page', 1))
        per_page = int(request.args.get('per_page', 10))
    except ValueError:
        return jsonify({'error': 'Parâmetros page e per_page devem ser inteiros'}), 400

    if page < 1 or per_page < 1:
        return jsonify({'error': 'page e per_page devem ser maiores que zero'}), 400

    offset = (page - 1) * per_page

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)

    # CASO ESPECIAL: busca exatamente "fornecedores"
    if query.lower() == 'fornecedores':
        sql = """
        SELECT nome, url, descricao, score FROM fornecedores
        WHERE url REGEXP 'https?://(www\\.)?[^/]+/?$'
        ORDER BY score DESC, data_captura DESC
        LIMIT %s OFFSET %s
        """
        cursor.execute(sql, (per_page, offset))
        results = cursor.fetchall()

        limite_por_dominio = 3
        contagem_dominios = defaultdict(int)
        resultados_filtrados = []

        for item in results:
            dominio = urlparse(item['url']).netloc.replace("www.", "")
            if contagem_dominios[dominio] < limite_por_dominio:
                resultados_filtrados.append(item)
                contagem_dominios[dominio] += 1

        cursor.close()
        conn.close()

        return jsonify({
            'page': page,
            'per_page': per_page,
            'results': resultados_filtrados
        })
         
    STOPWORDS = {"de", "do", "da", "para", "e", "em", "no", "na", "os", "as", "um", "uma"}

    # Remove palavras irrelevantes
    words = [w for w in query.lower().split() if w not in STOPWORDS]

    # Detecta segmento
    segmento_encontrado = None
    for segmento, termos in segmentos_palavras.items():
        for termo in termos:
            if termo in words:
                segmento_encontrado = segmento
                break
        if segmento_encontrado:
                break

    # Se achou o segmento, força a busca só pelo termo principal
    if segmento_encontrado and segmentos_palavras[segmento_encontrado]:
         termo_principal = segmentos_palavras[segmento_encontrado][0]
         words = [termo_principal]
    else: 
    # Se depois de remover não sobrar nada, mantém original
        if not words:
            words = query.lower().split()
    


         
        
    

    if not words:
        cursor.close()
        conn.close()
        return jsonify({'results': []})

    # Gera variações apenas dos termos finais definidos acima
    variacoes = []
    for w in words:
        variacoes.extend(gerar_variacoes(w))

    
    # Garante que não há duplicatas
    variacoes = list(set(variacoes))
    

    like_clauses_nome = ' OR '.join(['nome LIKE %s' for _ in variacoes])
    like_clauses_desc = ' OR '.join(['descricao LIKE %s' for _ in variacoes])

    sql = f"""
    SELECT nome, url, descricao, score FROM fornecedores
    WHERE
   (
      ({like_clauses_nome})
      OR
      ({like_clauses_desc})
   )
   AND (nome LIKE %s OR descricao LIKE %s)

    ORDER BY
    (CASE WHEN {like_clauses_nome} THEN 1 ELSE 0 END) DESC,
    (CASE WHEN url REGEXP '^https?://[^/]+/?$' THEN 1 ELSE 0 END) DESC,
    score DESC,
    data_captura DESC
    LIMIT %s OFFSET %s
"""

    params = [f"%{w}%" for w in variacoes]  # para nome
    params += [f"%{w}%" for w in variacoes]  # para descricao
    params += [f"%{w}%" for w in variacoes]  # para ORDER BY CASE WHEN

    # Aqui a última palavra como obrigatória
    ultima_palavra = words[-1]
    params.append(f"%{ultima_palavra}%")
    params.append(f"%{ultima_palavra}%")


    params.extend([per_page, offset])

    cursor.execute(sql, params)
    results = cursor.fetchall()

    limite_por_dominio = 3
    contagem_dominios = defaultdict(int)
    resultados_filtrados = []

    for item in results:
        dominio = urlparse(item['url']).netloc.replace("www.", "")
        if contagem_dominios[dominio] < limite_por_dominio:
            resultados_filtrados.append(item)
            contagem_dominios[dominio] += 1

    cursor.close()
    conn.close()

    return jsonify({
        'page': page,
        'per_page': per_page,
        'results': resultados_filtrados
    })




def gerar_variacoes(palavra):
    variacoes = set()
    variacoes.add(palavra)
    if palavra.endswith('s'):
        variacoes.add(palavra[:-1])  # camisas -> camisa
    else:
        variacoes.add(palavra + 's')  # camisa -> camisas
    return list(variacoes)

@app.route('/sitemap.xml')
def sitemap():
    return send_from_directory('.', 'sitemap.xml')

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')




if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)

