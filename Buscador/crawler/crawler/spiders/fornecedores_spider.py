import scrapy
from urllib.parse import urlparse, urljoin
from datetime import datetime
from crawler.calcular_score import calcular_score

class FornecedoresSpider(scrapy.Spider):
    name = "fornecedores"

    allowed_domains = ["inprima.com.br/"]
    start_urls = [
        "https://inprima.com.br/",
        
        
        
    
    

    
        
        


    ]

    def __init__(self, *args, **kwargs):
        super(FornecedoresSpider, self).__init__(*args, **kwargs)
        import mysql.connector
        self.conn = mysql.connector.connect(
             host='yamabiko.proxy.rlwy.net',
            port=46378,  
            user='root',  
            password='FRpRbhdjtxFfKrePUuutRsydcjwiBPdL',
            database='railway'  
        )
        self.cursor = self.conn.cursor()

        # Dicionário de segmentos e palavras-chave associadas
        self.segmentos_palavras = {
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

    def detectar_segmento(self, texto):
        texto = texto.lower()
        for segmento, palavras in self.segmentos_palavras.items():
            for palavra in palavras:
                if palavra in texto:
                    return segmento
        return "Outro"

    def parse(self, response):
        title = response.css("title::text").get(default="").strip()
        descricao = response.css("meta[name='description']::attr(content)").get(default="").strip()
        email = response.xpath('//a[starts-with(@href, "mailto:")]/@href').re_first(r'mailto:(.+)')
        telefone = response.xpath('//a[starts-with(@href, "tel:")]/@href').re_first(r'tel:(.+)')

        score = calcular_score(title,descricao, email, telefone or "")

        # Concatena campos para detectar segmento
        texto_busca = " ".join(filter(None, [title, descricao, email or "", telefone or ""]))
        segmento = self.detectar_segmento(texto_busca)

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

        self.cursor.execute(sql, (
            title,
            response.url,
            descricao,
            email,
            telefone,
            score,
            datetime.now(),
            segmento
        ))
        self.conn.commit()

        base_url = f"{urlparse(response.url).scheme}://{urlparse(response.url).netloc}"
        links = response.css("a::attr(href)").getall()
        for link in links:
            full_link = urljoin(base_url, link)
            if full_link.startswith(base_url):
                yield scrapy.Request(full_link, callback=self.parse)

    def closed(self, reason):
        self.cursor.close()
        self.conn.close()


