import pymysql
from pymysql.err import IntegrityError

class FornecedoresPipeline:
    def open_spider(self, spider):
        self.conn = pymysql.connect(
            host='yamabiko.proxy.rlwy.net',
            port=46378,  
            user='root',  
            password='FRpRbhdjtxFfKrePUuutRsydcjwiBPdL',
            database='railway'  ,
            charset='utf8mb4',
            cursorclass=pymysql.cursors.DictCursor
        )
        self.cursor = self.conn.cursor()

    def close_spider(self, spider):
        self.cursor.close()
        self.conn.close()

    def process_item(self, item, spider):
        sql = """
            INSERT INTO fornecedores (nome, url, descricao, email, telefone, score)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                nome=VALUES(nome),
                descricao=VALUES(descricao),
                email=VALUES(email),
                telefone=VALUES(telefone),
                score=VALUES(score),
                data_captura=NOW()
        """
        try:
            self.cursor.execute(sql, (
                item.get('nome'),
                item.get('url'),
                item.get('descricao'),
                item.get('email'),
                item.get('telefone'),
                item.get('score', 0)
            ))
            self.conn.commit()
        except IntegrityError as e:
            spider.logger.error(f"Erro ao inserir item: {e}")
        return item
