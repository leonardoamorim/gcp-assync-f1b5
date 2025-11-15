import time
from google.cloud import bigquery
from google.cloud import storage
import os

def verificar_datasetBQ_existe(client, project, dataset):
    """
    Verifica se um dataset existe no BigQuery. Se não existir, cria o dataset.
    """   
    try:        
        client.get_dataset(dataset) 
        print(f"Dataset '{dataset}' já existe.")
    except Exception as e:
        if "Not found" in str(e):
            print(f"Dataset '{dataset}' não encontrado. Criando agora...")
            dataset_ref  = bigquery.Dataset(f"{project}.{dataset}")
            client.create_dataset(dataset_ref , timeout=30)
            print(f"Dataset '{dataset}' criado com sucesso.")            
        else:
            raise e

def inferir_schema_do_csv(bucket_name, file_name):
    """
    Infere o schema do BigQuery a partir da primeira linha de um arquivo CSV no GCS.
    """
    try:
        storage_client = storage.Client()
        bucket = storage_client.bucket(bucket_name)
        blob = bucket.blob(file_name)
        first_line = blob.download_as_text().split('\n')[0]
        columns = first_line.split('|')
        print(f" nome das colunas -> {columns}")
        return [bigquery.SchemaField(column.strip(), "STRING") for column in columns]
    except Exception as e:
        raise RuntimeError(f"Erro ao inferir schema do arquivo CSV: {e}")

def move_file_after_bq_load(data, context):
    """Cloud Function to be triggered by Cloud Storage.
    This function loads a file into BigQuery and then moves it to another bucket.
    
    Args:
        data (dict): The Cloud Functions event payload.
        context (google.cloud.functions.Context): Metadata for the event.
    """
    time_init = time.time()

    client = bigquery.Client()

    storage_client = storage.Client()

    # Validar variáveis de ambiente e entrada
    project = os.getenv('GCP_PRO')
    dataset = os.getenv('DATASET')
    destination_bucket_name = os.getenv('DESTINATION_BUCKET', '').strip() or None  
    print(f'Projet: {project}, Dataset: {dataset}, Destination Bucket: {destination_bucket_name}')
    destination_bucket_name = None if (str(destination_bucket_name) == '' or destination_bucket_name is None) else destination_bucket_name

    if not project:
        raise ValueError("A variávei de ambiente GCP_PRO é obrigatória.")

    # Verificar ou criar dataset no BigQuery
    verificar_datasetBQ_existe(client, project, dataset)

    file_name = data.get("name", "")
    print(f'Validando o arquivo: {file_name}')

    if "merged" in file_name:

        print(f'Processando o arquivo: {file_name}')

        # Construct a BigQuery client object.
        # Inferir schema e configurar job de carregamento
        path_filename = data["name"].lstrip("/")       
        parts = data["name"].split('/')       
        tabela = parts[1].split('.')[0]
        table_id = f"{project}.{dataset}.{tabela}"
        schema = inferir_schema_do_csv(data['bucket'], data['name'])

        # Set job config
        # Se tabela não existir, cria com schema inferido
        job_config = bigquery.LoadJobConfig(
            schema = schema,
            skip_leading_rows=1,
            source_format=bigquery.SourceFormat.CSV,
            field_delimiter='|'
        )

        # Carregar dados no BigQuery
        uri = f'gs://{data["bucket"]}/{path_filename}'
        load_job = client.load_table_from_uri(uri, table_id, job_config=job_config)

        try:
            load_job.result()  # Aguarda o término do job
            print(f"Carregamento para '{table_id}' concluído com sucesso.")
            print(f"Tempo total: {time.time() - time_init:.2f}s")

            # After successful load, move the file to another bucket
            source_bucket = storage_client.bucket(data['bucket'])
            source_blob = source_bucket.blob(data['name'])

            if destination_bucket_name is None:
                # Delete the original blob
                source_blob.delete()
                print(f'Successfully deleted "{data["name"]}"')
            else:
                # Check if the destination bucket exists, and if not, create it
                if not storage_client.lookup_bucket(destination_bucket_name):
                    destination_bucket = storage_client.create_bucket(destination_bucket_name)
                else:
                    destination_bucket = storage_client.bucket(destination_bucket_name)
                # Define the new path in the destination bucket including the folder
                new_blob_name = f"{destination_bucket_name}/{table}/join_cold/{data['name']}"
                # Copy to new destination
                new_blob = source_bucket.copy_blob(source_blob, destination_bucket, new_blob_name)
                print(f'Successfully moved "{data["name"]}" to {destination_bucket_name}')               
        
        except Exception as e:
            print(f'Error: {e}')
            raise e