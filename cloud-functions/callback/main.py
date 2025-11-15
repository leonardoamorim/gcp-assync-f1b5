from google.cloud import bigquery
import time
import os
import time


# Função que grava o Callback no BQ
def save_callback_BQ(client, project, dataset, table, data):
    # Inicializando a tabela
    table_id = f'{project}.{dataset}.{table}'

    # Criando o schema da tabela
    schema = [
        bigquery.SchemaField('status', 'STRING', mode='REQUIRED'),
        bigquery.SchemaField('responses', 'STRING', mode='REQUIRED'),
        bigquery.SchemaField('file_name_lotes', 'STRING', mode='REQUIRED'),
        bigquery.SchemaField('start_time', 'TIMESTAMP', mode='REQUIRED'),
        bigquery.SchemaField('total_time', 'FLOAT', mode='REQUIRED')
    ]

    # Ver se a tabela existe senão criar
    try:
        table = client.get_table(table_id)
    except:
        table = bigquery.Table(table_id, schema=schema)
        table = client.create_table(table)

    # Preparando os dados
    status = data['status']
    responses = str(data.get('responses', ''))
    file_name_lote = str(data['file_name_lote'])
    # Convertendo start_time para TIMESTAMP e total_time para FLOAT
    try:
        start_time = time.strptime(data.get('start_time', '1970-01-01 00:00:00'), '%Y-%m-%d %H:%M:%S')
    except ValueError:
        start_time = time(1970, 1, 1)  # Valor padrão em caso de falha

    try:
        total_time = float(data.get('total_time', 0))
    except ValueError:
        total_time = 0.0  # Valor padrão em caso de falha

    # Preparando o registro
    row = {
            'status': status,
            'responses': responses,
            'file_name_lotes': file_name_lote,
            'start_time': start_time,
            'total_time': total_time
        }
    
    # Inserindo o registro
    errors = client.insert_rows_json(table, [row])
    if errors == []:
        print('Success: Callback saved')
        return 'Success: Callback saved', 200
    else:
        print(f'Error: Callback not saved | {errors}')
        return 'Error: Callback not saved', 400

# Função que cria a tabela final a partir dos joins    
def create_final_table(client, project, dataset, file_name_lotes, write_mode):

    file_base = file_name_lotes[0].split('_lote_')[0]

    # Checando se a tabela final já existe
    try:
        # Criando a tabela final
        sql = f"""
        CREATE OR REPLACE TABLE `{project}.{dataset}.{file_base}` AS
        SELECT * from `{project}.{dataset}.{file_base}*`
        """
        
        table = client.get_table(f'{project}.{dataset}.{file_base}')
        time_start = time.strftime("%Y%m%d%H%M%S")
        print_txt = f'Mode: {write_mode} - Start Job: {time_start}'
        print(print_txt)
        if write_mode == 'overwrite':
            print_txt = print_txt + ' | ' + f'Table {file_base} is already created | Overwriting it'
            client.delete_table(f'{project}.{dataset}.{file_base}', not_found_ok=True)
            
        elif write_mode == 'append':
            print_txt = print_txt + ' | ' + f'Table {file_base} is already created | Appending to it'
        
        else:
            name_table = f'NEW{file_base}_{time_start}'
            print_txt = print_txt + ' | ' + f'Table {file_base} is already created | Creating a new one: {name_table}'
            sql = f"""
            CREATE OR REPLACE TABLE `{project}.{dataset}.{name_table}` AS
            SELECT * from `{project}.{dataset}.{file_base}*`
            """
        
    except Exception as e:
        print_txt = print_txt + ' | ' + f'Table {file_base} not found | {e} | Creating it'
        
    print(print_txt)

    # Executando o SQL e checando se deu certo
    try:
        query_job = client.query(sql)
        query_job.result()
        print_txt = print_txt + ' | Success: Final Table created'
        print(f'Success: Final Table created')
    
    except Exception as e:
        print_txt = print_txt + f' | Error: Final Table not created | {e}'
        print(f'Error: Final Table not created | {e}')
        return print_txt, 400

    # Deletando as tabelas de lote
    del_error = False
    for file_name in file_name_lotes:
        lotes = file_name.split('_lote_')[1].split('.')[0]
        table_id = f'{project}.{dataset}.{file_base}{lotes}'
        try:
            client.delete_table(table_id, not_found_ok=True)
            print(f'Success: Table {table_id} deleted')
            print_txt = print_txt + f' | Success: Table {table_id} deleted'
            
        except Exception as e:
            del_error = True
            print(f'Error: Table {table_id} not deleted | {e}')
            print_txt = print_txt + f' | Error: Tables not deleted ## {e} ## But the final table was created'
    print_txt = print_txt if not del_error else 'STND|' + print_txt
    
    return print_txt, 201

# Função Orquestradora que Salva o resultado no BQ e Cria a Tabela Final A apartir dos joins  
def orch_callback(data, project, dataset, table_status, write_mode):

    # Inicializando o cliente do BQ
    client = bigquery.Client()

    # Preparando os dados
    file_name_lotes = data['file_name_lote']

    # Salvando o Callback no BQ
    result_save, http_status = save_callback_BQ(client, project, dataset, table_status, data)
    if http_status == 400:
        return result_save, http_status
    
    return create_final_table(client, project, dataset, file_name_lotes, write_mode)

# Função que recebe o request do callback e chama o orquestrador
def callback_DSP(request):

    # Checando se o request é um POST
    if request.method != 'POST':
        return 'Error: Method not allowed', 405
    
    # Recebendo os dados do request
    request_json = request.get_json()
    if 'status' not in request_json and 'file_name_lote' not in request_json:
        return 'Error: Missing parameters', 400
    else:
        data = request_json

    # Inicializando o cliente do Storage, dataset, tabela de status e modo de gravação
    project = os.getenv('GCP_PRO')
    dataset = os.getenv('DATASET')
    table_status = os.getenv('TABLE_STATUS', 'callback_status')
    write_mode = os.getenv('WRITE_MODE', 'NEW')

    return orch_callback(data, project, dataset, table_status, write_mode)

        
    


    

    
    
    