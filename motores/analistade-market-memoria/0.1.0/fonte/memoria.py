"""Memória empírica por projeto; reavalia observações, não soma relatórios."""
from contextlib import closing
from datetime import date
from .armazem import Armazem
from .campanhas import texto
from .padroes import comparar

CAMPOS=("produto_id","canal","atributo","metrica","origem_id","campanha_id",
        "contexto_id","dia","valor","expostos","eventos")

class Memoria(Armazem):
    def __init__(self,path):
        super().__init__(path)
        with closing(self._connect()) as c,c:
            c.execute("""CREATE TABLE IF NOT EXISTS padroes_observacoes (
                projeto INTEGER NOT NULL REFERENCES projetos(id),
                produto_id TEXT NOT NULL, canal TEXT NOT NULL, atributo TEXT NOT NULL,
                metrica TEXT NOT NULL, origem_id TEXT NOT NULL, campanha_id TEXT NOT NULL,
                contexto_id TEXT NOT NULL, dia TEXT NOT NULL, valor TEXT NOT NULL,
                expostos INTEGER, eventos INTEGER,
                PRIMARY KEY(projeto,atributo,metrica,origem_id),
                UNIQUE(projeto,produto_id,canal,atributo,metrica,campanha_id,contexto_id,dia,valor))""")
    def registrar(self,projeto,d):
        r=comparar(d)
        if r["natureza"]!="proprio_autorizado":
            raise ValueError("Dados demonstrativos não podem integrar a memória própria.")
        rows=[]
        for x in d["observacoes"]:
            row={k:texto(x,k) for k in ("origem_id","campanha_id","contexto_id","dia","valor")}
            row.update(produto_id=r["produto_id"],canal=r["canal"],atributo=r["atributo"],metrica=r["metrica"],
                       dia=date.fromisoformat(row["dia"]).isoformat(),expostos=x.get("expostos"),eventos=x.get("eventos"))
            rows.append(row)
        novos=repetidos=0
        with closing(self._connect()) as c,c:
            c.execute("BEGIN IMMEDIATE")
            if not c.execute("SELECT 1 FROM projetos WHERE id=?",(projeto,)).fetchone():
                raise ValueError("Projeto inexistente.")
            for row in rows:
                old=c.execute("SELECT "+",".join(CAMPOS)+" FROM padroes_observacoes WHERE projeto=? AND atributo=? AND metrica=? AND origem_id=?",
                              (projeto,row["atributo"],row["metrica"],row["origem_id"])).fetchone()
                if old:
                    if dict(old)!=row:raise ValueError("Conflito de origem na memória: "+row["origem_id"])
                    repetidos+=1;continue
                import sqlite3
                try:
                    c.execute("INSERT INTO padroes_observacoes(projeto,"+",".join(CAMPOS)+") VALUES ("+",".join("?" for _ in range(len(CAMPOS)+1))+")",(projeto,*(row[k] for k in CAMPOS)))
                except sqlite3.IntegrityError as exc:
                    raise ValueError("Sobreposição de observações da memória.") from exc
                novos+=1
        return dict(novos=novos,repetidos=repetidos)
    def catalogo(self,projeto):
        with closing(self._connect()) as c:
            return [dict(r) for r in c.execute("""SELECT produto_id,canal,atributo,metrica,valor,
                      MIN(dia) inicio, MAX(dia) fim, COUNT(*) linhas FROM padroes_observacoes
                      WHERE projeto=? GROUP BY produto_id,canal,atributo,metrica,valor
                      ORDER BY produto_id,canal,atributo,metrica,valor""",(projeto,))]
    def avaliar(self,projeto,produto_id,canal,atributo,metrica,valor_a,valor_b,inicio,fim):
        d=dict(tipo="comparar_padroes",natureza="proprio_autorizado",
               produto_id=produto_id,canal=canal,atributo=atributo,metrica=metrica,
               valor_a=valor_a,valor_b=valor_b,inicio=inicio,fim=fim)
        for k in ("produto_id","canal","atributo","metrica","valor_a","valor_b"):
            d[k]=texto(d,k)
        a,b=date.fromisoformat(inicio),date.fromisoformat(fim)
        if not 0<=(b-a).days<=365:raise ValueError("Janela inválida.")
        d.update(inicio=a.isoformat(),fim=b.isoformat())
        with closing(self._connect()) as c:
            rows=c.execute("""SELECT """+",".join(CAMPOS)+""" FROM padroes_observacoes
              WHERE projeto=? AND produto_id=? AND canal=? AND atributo=? AND metrica=?
              AND valor IN (?,?) AND dia BETWEEN ? AND ? ORDER BY dia,origem_id LIMIT 10001""",
              (projeto,*(d[k] for k in ("produto_id","canal","atributo","metrica","valor_a","valor_b","inicio","fim")))).fetchall()
        if not rows:raise ValueError("Sem observações no escopo selecionado.")
        if len(rows)>10000:raise ValueError("Mais de 10000 observações; reduza a janela.")
        d["observacoes"]=[dict(r,natureza="proprio_autorizado",unidade="eventos_unicos_por_dia") for r in rows]
        return comparar(d)
