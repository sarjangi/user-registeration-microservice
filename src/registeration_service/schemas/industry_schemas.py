# config/industries/schemas.py
import yaml
import logging
from pathlib import Path
from typing import List,Dict, Any
from ..core.setting import Settings  # Maintain your current import path

class IndustryConfig:
    def __init__(self, name: str, verification_methods: List[str], fields: Dict[str, Any]):
        self.name = name
        self.verification_methods = verification_methods
        self.mandatory_fields = fields.get('mandatory_fields', [])
        self.optional_fields = fields.get('optional_fields', [])

    def get_validation_schema(self) -> Dict[str, Any]:
        """Returns the validation schema structure"""
        return {
            'mandatory_fields': self.mandatory_fields,
            'optional_fields': self.optional_fields,
            'verification_methods': self.verification_methods
        }
    
class IndustryManager:
    def __init__(self, settings: Settings):
        self.settings = settings
        self.industries = {}
        self.load_industry_schemas()
        
    def load_industry_schemas(self) -> Dict[str, Any]:
        """Load industry-specific schemas from YAML files with proper error handling"""
        schemas = {}
        schema_dir = self.settings.DEFAULT_INDUSTRY_SCHEMA_DIR
        
        if not schema_dir.exists():
            logging.error(f"Schema directory not found: {schema_dir}")
            return schemas

        for yaml_file in schema_dir.glob("*.yaml"):
            try:
                with open(yaml_file, 'r') as f:
                    schema = yaml.safe_load(f)
                    
                    # Add validation checks
                    if not schema or not isinstance(schema, dict):
                        continue
                    industry = IndustryConfig(
                        name=schema['name'],
                        verification_methods=schema['verification_methods'],
                        fields={
                            'mandatory_fields': schema.get('mandatory_fields', []),
                            'optional_fields': schema.get('optional_fields', [])
                        }
                    )    
                    self.industries[industry.name] = industry
                    
            except yaml.YAMLError as e:
                logging.error(f"Invalid YAML in {yaml_file}: {str(e)}")
            except Exception as e:
                logging.error(f"Error loading {yaml_file}: {str(e)}")

        return self.industries