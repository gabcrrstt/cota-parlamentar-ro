import zipfile
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def zip_amostra(tmp_path):
    """Amostra FICTÍCIA no formato do arquivo anual da CEAP, compactada como o original."""
    destino = tmp_path / "Ano-2025.csv.zip"
    with zipfile.ZipFile(destino, "w") as z:
        z.write(FIXTURES / "ano_amostra.csv", "Ano-2025.csv")
    return destino
