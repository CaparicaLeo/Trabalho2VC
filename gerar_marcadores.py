import cv2
import os

def gerar_marcadores_com_borda():
    # Cria a pasta
    if not os.path.exists('marcadores'):
        os.makedirs('marcadores')

    dicionario_aruco = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_6X6_250)

    for i in range(7):
        # Gera o marcador puro (200x200)
        imagem_marcador = cv2.aruco.generateImageMarker(dicionario_aruco, i, 200)
        
        # O truque mágico: adiciona 40 pixels de borda branca em todas as direções
        imagem_com_borda = cv2.copyMakeBorder(
            imagem_marcador, 
            top=40, bottom=40, left=40, right=40, 
            borderType=cv2.BORDER_CONSTANT, 
            value=[255, 255, 255] # Cor Branca
        )
        
        caminho_salvar = os.path.join('marcadores', f'marcador_id{i}.png')
        cv2.imwrite(caminho_salvar, imagem_com_borda)
        print(f"Marcador ID {i} gerado com sucesso!")

if __name__ == "__main__":
    gerar_marcadores_com_borda()