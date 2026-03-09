# from typing import List, Dict, Optional
from aixblock_ml.model import AIxBlockMLBase


class MyModel(AIxBlockMLBase):

    is_init_model_trial = False
    model_trial_public_url = ""
    model_trial_local_url = ""

    # def predict(self, tasks: List[Dict], context: Optional[Dict] = None, **kwargs) -> List[Dict]:
    #     """ 
    #     """
    #     print(f'''\
    #     Run prediction on {tasks}
    #     Received context: {context}
    #     Project ID: {self.project_id}
    #     Label config: {self.label_config}
    #     Parsed JSON Label config: {self.parsed_label_config}''')
    #     return []

    # def fit(self, event, data, **kwargs):
    #     old_data = self.get('my_data')
    #     old_model_version = self.get('model_version')
    #     print(f'Old data: {old_data}')
    #     print(f'Old model version: {old_model_version}')

    #     # store new data to the cache
    #     self.set('my_data', 'my_new_data_value')
    #     self.set('model_version', 'my_new_model_version')
    #     print(f'New data: {self.get("my_data")}')
    #     print(f'New model version: {self.get("model_version")}')

    #     print('fit() completed successfully.')

    def action(self, project, command, collection, **kwargs):
        print(f"""
                project: {project},
                command: {command},
                collection: {collection},
                kwargs: {kwargs}
            """)
        if command.lower() == "train":
            return {"message": "train completed successfully"}
        
        elif command.lower() == "tensorboard":
            return {"message": "tensorboardx started successfully"}
        
        elif command.lower() == "dashboard":
            # link = promethus_grafana.generate_link_public("ml_00")
            return {"Share_url": ""}
        
        elif command.lower() == "predict":
            return {"message": "predict completed successfully"}

        elif command.lower() == "toolbar":
             
            return {"message": "command not supported", "result": None}


    def model(self, **kwargs):
        return {"share_url": "", 'local_url': ""}

    def model_trial(self, project, **kwargs):
        return {"share_url": "", 'local_url': ""}

    def download(self, project, **kwargs):
        return super(self).download(project, **kwargs)
