from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Rif(Base):
    __tablename__ = "rif"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    numero: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    comunicacoes: Mapped[list["Comunicacao"]] = relationship(back_populates="rif")


class Comunicacao(Base):
    __tablename__ = "comunicacao"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    rif_id: Mapped[int] = mapped_column(ForeignKey("rif.id"))
    indexador: Mapped[int | None] = mapped_column(Integer, index=True)
    id_comunicacao: Mapped[str | None] = mapped_column(String(64))
    banco: Mapped[str | None] = mapped_column(String(80), index=True)
    segmento: Mapped[str | None] = mapped_column(String(255))
    periodo: Mapped[str | None] = mapped_column(String(120))
    cidade: Mapped[str | None] = mapped_column(String(120))
    agencia_comunicante: Mapped[str | None] = mapped_column(String(255))
    arquivo_origem: Mapped[str | None] = mapped_column(String(512))

    rif: Mapped[Rif] = relationship(back_populates="comunicacoes")
    titulares: Mapped[list["Titular"]] = relationship(back_populates="comunicacao")
    envolvidos: Mapped[list["Envolvido"]] = relationship(back_populates="comunicacao")
    ocorrencias: Mapped[list["Ocorrencia"]] = relationship(back_populates="comunicacao")


class Titular(Base):
    __tablename__ = "titular"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    nome: Mapped[str | None] = mapped_column(String(255))
    cpf_cnpj: Mapped[str | None] = mapped_column(String(32), index=True)
    agencia: Mapped[str | None] = mapped_column(String(64))
    conta: Mapped[str | None] = mapped_column(String(64))
    data_abertura: Mapped[str | None] = mapped_column(String(32))
    data_atualizacao: Mapped[str | None] = mapped_column(String(32))

    comunicacao: Mapped[Comunicacao] = relationship(back_populates="titulares")


class Valor(Base):
    __tablename__ = "valor"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    total: Mapped[float | None] = mapped_column(Numeric(16, 2))
    credito: Mapped[float | None] = mapped_column(Numeric(16, 2))
    debito: Mapped[float | None] = mapped_column(Numeric(16, 2))
    provisionamento: Mapped[float | None] = mapped_column(Numeric(16, 2))
    proposta: Mapped[float | None] = mapped_column(Numeric(16, 2))


class Envolvido(Base):
    __tablename__ = "envolvido"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    documento: Mapped[str | None] = mapped_column(String(32), index=True)
    nome: Mapped[str | None] = mapped_column(String(255), index=True)
    papel: Mapped[str | None] = mapped_column(String(80), index=True)

    comunicacao: Mapped[Comunicacao] = relationship(back_populates="envolvidos")


class Ocorrencia(Base):
    __tablename__ = "ocorrencia"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    codigo: Mapped[str | None] = mapped_column(String(64), index=True)
    descricao: Mapped[str | None] = mapped_column(Text)
    base_legal: Mapped[str | None] = mapped_column(Text)

    comunicacao: Mapped[Comunicacao] = relationship(back_populates="ocorrencias")


class ResumoCredito(Base):
    __tablename__ = "resumo_credito"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    tipo: Mapped[str | None] = mapped_column(String(120))
    quantidade: Mapped[int | None] = mapped_column(Integer)
    valor: Mapped[float | None] = mapped_column(Numeric(16, 2))


class ResumoDebito(Base):
    __tablename__ = "resumo_debito"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    tipo: Mapped[str | None] = mapped_column(String(120))
    quantidade: Mapped[int | None] = mapped_column(Integer)
    valor: Mapped[float | None] = mapped_column(Numeric(16, 2))


class Remetente(Base):
    __tablename__ = "remetente"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    nome: Mapped[str | None] = mapped_column(String(255))
    cpf_cnpj: Mapped[str | None] = mapped_column(String(32), index=True)
    atividade: Mapped[str | None] = mapped_column(Text)
    quantidade: Mapped[int | None] = mapped_column(Integer)
    valor: Mapped[float | None] = mapped_column(Numeric(16, 2))


class Destinatario(Base):
    __tablename__ = "destinatario"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    nome: Mapped[str | None] = mapped_column(String(255))
    cpf_cnpj: Mapped[str | None] = mapped_column(String(32), index=True)
    atividade: Mapped[str | None] = mapped_column(Text)
    quantidade: Mapped[int | None] = mapped_column(Integer)
    valor: Mapped[float | None] = mapped_column(Numeric(16, 2))


class InformacaoComplementar(Base):
    __tablename__ = "informacao_complementar"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    comunicacao_id: Mapped[int] = mapped_column(ForeignKey("comunicacao.id"))
    texto: Mapped[str] = mapped_column(Text)


class ArquivoProcessado(Base):
    __tablename__ = "arquivo_processado"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    caminho: Mapped[str] = mapped_column(String(512))
    tipo: Mapped[str] = mapped_column(String(32))
    status: Mapped[str] = mapped_column(String(32))
    hash_sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    processado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class LogProcessamento(Base):
    __tablename__ = "log_processamento"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nivel: Mapped[str] = mapped_column(String(16), index=True)
    mensagem: Mapped[str] = mapped_column(Text)
    arquivo: Mapped[str | None] = mapped_column(String(512))
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
