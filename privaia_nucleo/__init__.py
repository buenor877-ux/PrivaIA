"""PrivaIA: esconde dados pessoais antes de um texto ir para uma IA."""

from privaia_nucleo.detector import Mascarador, mascarar, restaurar, sobrou_etiqueta

__all__ = ["Mascarador", "mascarar", "restaurar", "sobrou_etiqueta"]
