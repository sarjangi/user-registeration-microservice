from jsonschema import validate, ValidationError
from html import escape
import logging
logger = logging.getLogger(__name__)

def validate_industry_data(data: dict, schema: dict):
    """Validate user data against industry schema"""


    properties = {}
    required = []
    
    # Process mandatory fields
    for field in schema.get('mandatory_fields', []):
        field_schema = {'type': field['type']}
        
        # Add validation rules
        for rule in ['pattern', 'min_length', 'max_length', 'format', 'enum']:
            if rule in field:
                json_schema_rule = rule if rule != 'min_length' else 'minLength'
                json_schema_rule = rule if rule != 'max_length' else 'maxLength'
                field_schema[json_schema_rule] = field[rule]
        
        properties[field['name']] = field_schema
        required.append(field['name'])
    
    # Process optional fields
    for field in schema.get('optional_fields', []):
        field_schema = {'type': field['type']}
        if 'default' in field:
            field_schema['default'] = field['default']
        properties[field['name']] = field_schema

    json_schema= {
        "type": "object",
        "properties": {
            "user_data": {                  # Wrap fields under "user_data"
                "type": "object",
                "properties": properties,
                "required": required,
                "additionalProperties": True
            }
        },
        "required": ["user_data"]            # Require the nested object
    }

    try:
        validate(instance=data["user_data"], schema=json_schema)
        logger.debug(f"Validation passed for data: {data}")
    except ValidationError as e:
        logger.error(f"Validation failed: {e.message}")
        raise ValueError(f"Invalid data: {e.message.split('\n')[0]}")
    

    """Check all required verification methods are provided"""
    missing = [method for method in schema.get('verification_methods', [])
              if method not in data["contact_info"]]
    if missing:
        raise ValueError(f"Missing contact methods: {', '.join(missing)}")
    
def sanitize_input(data: dict) -> dict:
        sanitized = {}
        for key, value in data.items():
            if isinstance(value, str):
                # Prevent XSS
                sanitized[key] = escape(value.strip())
                # Prevent SQL injection
                if any(char in value for char in [";", "--", "/*", "*/"]):
                    raise ValidationError("Invalid characters in input")
            else:
                sanitized[key] = value
        return sanitized