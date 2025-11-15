from google.cloud import storage
import pandas as pd
from io import StringIO
import re

def extract_file_parts(file_name):
    """
    Extrai partes específicas do nome do arquivo.

    Args:
        file_name (str): O nome completo do arquivo.

    Returns:
        tuple: Contendo as seguintes partes extraídas:
            - Primeiro valor antes do primeiro underscore ('_').
            - Valor entre o primeiro e o segundo underscore ('_').
            - Resto do nome do arquivo após o segundo underscore ('_').
    """
    # Dividindo o nome do arquivo pelo separador '/'
    parts = file_name.split('/')
    print(f"Nome do arquivo -> {parts}")

    # Dividindo a última parte pelos dois primeiros underscores
    before_underscore = parts[-1].split('_', 2)

    # Retorna as partes extraídas
    return parts[-1], before_underscore

def write_files(data, file_name, bucket_destine):
    """
    Writes concatenated data to a CSV file in a destination bucket.

    Input Parameters:
    - data (pandas.DataFrame): Data to be written to the CSV file.
    - file_name (str): Name of the file to be created in the destination bucket.
    - bucket_destine (str): Name of the destination bucket where the file will be stored.

    Return:
    - tuple: (bool, str) where the first element indicates success (True) or failure (False)
             and the second element is a message describing the outcome.
    """
    client = storage.Client()
    bucket = client.bucket(bucket_destine)

    try:
        if isinstance(data, pd.DataFrame):
            csv_buffer = StringIO()
            data.to_csv(csv_buffer, sep='|', index=False)
            print(csv_buffer.getvalue()) 
            blob = bucket.blob(file_name)
            blob.upload_from_string(csv_buffer.getvalue(), content_type='text/csv', timeout=300)
            return True, f'File {file_name} uploaded successfully | {bucket_destine}'
        else:
            return False, f'Error: data is not a DataFrame'
    except Exception as e:
        return False, f'Error uploading file: {e}'


def moveFiles(move, list_files, bucket_name, bucket_destine):
    """
    Move or delete files between Google Cloud Storage buckets.

    Input Parameters:
    - move (int): 0 to keep the files, 1 to move to the destination bucket, >1 to move and delete the originals.
    - list_files (list): List of filenames to be moved.
    - bucket_name (str): Name of the source bucket.
    - bucket_destine (str): Name of the destination bucket.

    Return:
    - tuple: (bool, str) where the first element indicates success (True) or failure (False)
             and the second element is a message describing the outcome.
    """
    try:
        client = storage.Client()

        # Verificar buckets
        bucket_src = client.bucket(bucket_name)
        bucket_dest = client.bucket(bucket_destine)

        for file_name in list_files:
            blob = bucket_src.blob(file_name)

            if not blob.exists():
                return False, f'Error: File {file_name} does not exist in the bucket {bucket_name}'

            if move == 0:
                # Nenhuma movimentação será realizada
                return True, f'move 0: Files still in the same bucket'

            if move == 1:
                # Gerar novo nome para o arquivo no destino
                if re.search(r'hot', file_name):
                    new_name = file_name.replace("hot", "cold")
                else:
                    
                    result = extract_file_parts(file_name)
                   
                    # 2. Combinar tudo
                    base = f"{result[1][0]}_{result[1][1]}"
                    print(f" base name é: {base}")
                    new_name = f"{base}/join_cold/{result[0]}"                    

                # Copiar o blob para o bucket de destino
                new_blob = bucket_dest.blob(new_name)
                new_blob.rewrite(blob)

            if move > 1:
                # Excluir o blob original
                blob.delete()

        moved = "moved" if move == 1 else "deleted"
        return True, f'move {move}: Files {moved} successfully'

    except Exception as e:
        return False, f'moveFiles - Error: {e}'


def list_concate(request):
    """
    Reads CSV files from a bucket, concatenates the data, and stores the result in another bucket.

    Input Parameters:
    - request (flask.Request): Request object containing a JSON with information about the files and buckets.

    Return:
    - tuple: (dict, int) where the dictionary contains the status of the operation and a message, and the integer is the HTTP status code.
    """
    request_json = request.get_json()
    if request_json and 'bucket_destine' in request_json and 'file_name' in request_json and 'list_files' in request_json and 'bucket_name' in request_json:
        data = request_json
        
        try:
            list_files = data['list_files']
            bucket_name = data.get('bucket_name', 'dhuo-dsp')
            bucket_destine = data.get('bucket_destine')
            move = data.get('move', 0)
            delimiter = data.get('delimiter', '|')
            move = int(move.strip()) if isinstance(move, str) else move
            dfs = []
            client = storage.Client()
            bucket = client.bucket(bucket_name)

            for i, file_name in enumerate(list_files):
                blob = bucket.blob(file_name)

                if not blob.exists():
                    return {'status': False, 'message': f'File {file_name} not found in {bucket_name}'}, 400

                blob_content = blob.download_as_text()
                df = pd.read_csv(StringIO(blob_content), dtype=str, delimiter=delimiter, low_memory=False, on_bad_lines='skip')
                rows, cols = df.shape
                print(f"#### TESTE VINICIUS ####")
                print(f"Linhas: {rows}, Colunas: {cols}")
                dfs.append(df)

            concatenated_data = pd.concat(dfs, ignore_index=True)
            rows, cols = concatenated_data.shape
            print(f"#### TESTE VINICIUS ####")
            print(f"concatenated_data Linhas: {rows}, Colunas: {cols}")

            # garantia do nome do arquivo merged
            result = extract_file_parts(file_name)
            name = f"merged/{result[1][0]}.csv"

            sts_w, msg = write_files(concatenated_data, name, bucket_destine)
            msg_ret = f'lot {i+1}/{len(list_files)} | sts_w: {sts_w} - msg: {msg}'
            print(msg_ret)

            sts_d, msg_d = moveFiles(move, list_files, bucket_name, bucket_destine)
            print(sts_d, msg_d)
            msg_ret += f' | sts_d: {sts_d} - msg_d: {msg_d}'
            return {'status': sts_w, 'message': msg_ret}, 200

        except Exception as e:
            print(f'Error: {e}')
            return {'status': False, 'message': str(e)}, 500
    else:
        return {'status': False, 'message': 'Invalid request'}, 400