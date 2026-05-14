import cv2
import numpy as np

def gerar_cartela_centralizada():
    dicionario = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)
    
    # Criando uma folha um pouco mais alta para caber o layout em arco
    folha = np.ones((800, 1200), dtype=np.uint8) * 255

    def adicionar_marcador(id_marc, x, y, tamanho, texto):
        marcador = cv2.aruco.generateImageMarker(dicionario, id_marc, tamanho)
        folha[y:y+tamanho, x:x+tamanho] = marcador
        cv2.putText(folha, f"ID {id_marc} - {texto}", (x, y - 15), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 0), 2)

    # 1. BASE centralizada (Colocada na parte superior para sua mão vir de baixo e não tampar a visão da câmera)
    adicionar_marcador(2, 500, 200, 200, "BASE (ANCORA)")

    # 2. FUROS distribuídos em formato de ARCO abaixo da base
    adicionar_marcador(3, 200, 450, 150, "Nota DO")
    adicionar_marcador(4, 400, 550, 150, "Nota RE")
    adicionar_marcador(5, 650, 550, 150, "Nota MI")
    adicionar_marcador(6, 850, 450, 150, "Nota FA")

    # Textos de instrução
    cv2.putText(folha, "CARTELA DE TESTE - OCARINA VIRTUAL", (320, 60), 
                cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 0), 3)
    cv2.putText(folha, "DICA DE OURO: Cuide para o seu braco nao cobrir a BASE (ID 2).", (220, 110), 
                cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2)

    cv2.imwrite("cartela_ocarina_nova.png", folha)
    print("Sucesso! Arquivo 'cartela_ocarina_nova.png' gerado na pasta do projeto.")

if __name__ == "__main__":
    gerar_cartela_centralizada()