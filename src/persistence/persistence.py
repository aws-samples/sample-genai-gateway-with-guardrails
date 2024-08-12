import time
import json
import aioboto3
import asyncio
from src.controllers.gatewayconfig import GatewayConfig
import os
from src.utils.gatewaylogger import Glogger

class ConcurrentPersistence:
    PERSISTENCE_ENABLED = GatewayConfig.get("persistence")['enabled']
    
    async def publish_to_kinesis(self, data_dict: dict, streamname: str):
        start_time = time.perf_counter()
        request_id = data_dict['requestid']
        transaction_id = data_dict['transactionid']
        Glogger.log(f"Persistence enabled is {self.PERSISTENCE_ENABLED}")
        if self.PERSISTENCE_ENABLED is False:
            Glogger.log(f"stream name is {streamname} and message is {data_dict}")
            Glogger.log(f"Persistence is disabled. Skipping persistence for request id {request_id} and transaction id {transaction_id}") 
            return
        session = aioboto3.Session()
        async with session.client('kinesis') as kinesis_client:
            dataresponse = await kinesis_client.put_record(
                StreamName=streamname,
                Data=json.dumps(data_dict),
                PartitionKey=transaction_id
            )
    
    async def async_concurrent_persist(self, payload_data, meta_data):
        persistence_start_time = time.perf_counter()
        request_id = meta_data['requestid']
        transaction_id = meta_data['transactionid']
        Glogger.log(f"LAYER: PERSISTENCE: Starting persistence for request id {request_id} and transaction id {transaction_id}")
        tasks = [
            asyncio.ensure_future(
                self.publish_to_kinesis(payload_data, GatewayConfig.get("persistence")['datastream'])
            ),
            asyncio.ensure_future(
                self.publish_to_kinesis(meta_data, GatewayConfig.get("persistence")['metadatastream'])
            ),
            asyncio.sleep(0.01) # This is needed to ensure no open connections to services stay open.
        ] 
        
        results = await asyncio.gather(*tasks)
        persistence_end_time = time.perf_counter()
        time_taken_to_persist = persistence_end_time - persistence_start_time
        Glogger.log(f"LAYER: PERSISTENCE: Finished persistence for request id {request_id} and transaction id {transaction_id} in {time_taken_to_persist:.6f} seconds. WORKERID=[{os.getpid()}]")
        
    async def check_persistence_by_request():
        return "Check persistence is WIP"
        