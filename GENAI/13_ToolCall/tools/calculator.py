def calculator(a, b, operation):
    if operation=='add':
        return a+b
    elif operation=="substraction":
        return a-b
    elif operation=="multiplication":
        return a*b
    elif operation=="devision":
        if b==0:
            return "Error: cannot devide by 0"
        else:
            return a/b
    return "Error: Unknown Operation"


CALCULATOR_TOOL = {
    "type": "function",
    "name": "calculator",
    "description":"Helps to perform add, substraction, multiplication and division of two numbers only",
    "parameters":{
        "type": "object",
        "properties": {
            "a" : {
                "type": "number"
            },
            "b" : {
                "type": "number"
            },
            "operation": {
                "type": "string",
                "enum": ["add" ,"substraction", "multiplication", "devision"]
            }
        },
        "required": ["a", "b", "operation"],
        "additionalProperties": False
    },
    "strict": True
}
