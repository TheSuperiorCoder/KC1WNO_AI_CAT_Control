import ollama
from cat_control.station import Station
from cat_control.resources.op_enums import LicenseClass
from cat_control.rig_utils import parse_frequency
import json

class AgentException(Exception):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason

class Agent:
    MAX_TOOL_CALLS = 10

    GET_RADIO_STATE = {
        "type": "function",
        "function": {
            "name": "get_radio_state",
            "description": "Get the radio's current frequency (MHz), mode, power (W) "
                                "and the operator's license class.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    }
    TUNE_RADIO = {
            "type": "function",
            "function": {
                "name": "tune_radio",
                "description": "Tune to a specific frequency, in MHz.",
                "parameters": {"type": "object", "properties": 
                               {"freq_mhz": {"type": "number", "description": "The frequency exactly as the operator wrote it, e.g. '14.260.000' or '14.26'. Do not convert it."}}, "required": ["freq_mhz"]},
            },
        }
    SET_MODE = {
                "type": "function",
                "function": {
                    "name": "set_mode",
                    "description": "Set a specific mode.",
                    "parameters": {"type": "object", "properties": 
                                   {"mode": {"type": "string", "description": "The mode, which can only be 'USB', 'LSB', 'CW', 'FM', 'AM', 'PKTUSB']"}}, "required": ["mode"]},
                },
            }
    SET_POWER = {
                    "type": "function",
                    "function": {
                        "name": "set_power",
                        "description": "Set a specific power in watts.",
                        "parameters": {"type": "object", "properties": 
                                       {"powerw": {"type": "number", "description": "The proposed power in watts."}}, "required": ["powerw"]},
                    },
                }
    
    def __init__(self, station, model):
        installed = [m.model for m in ollama.list().models]
        if model not in installed:
            try:
                ollama.pull(model)
            except Exception:
                raise AgentException("Unsupported model detected. Please use ollama list to list all valid models.")
        self.station = station
        self.model = model
        
        self.client = ollama.Client(timeout=60) 
        self.messages = [
            {"role": "system", "content": "You are a helpful assistant for a newly-licensed amateur radio operator. You control an amateur radio through tools. Always use the tools to read or change the radio; never guess its state. If a tool reports that an action is not allowed, explain the reason to the operator in plain language and suggest a legal alternative. Do not retry a refused action with different values unless the operator asks."}
        ]

        self.tools = {"get_radio_state": self.get_radio_state, "tune_radio": self.tune_radio, "set_mode": self.set_mode, "set_power": self.set_power}
        self.tool_schemas = self.get_tool_schemas()

        self.tool_props = {
        s["function"]["name"]: set(s["function"]["parameters"]["properties"]) for s in self.tool_schemas
}
    def ask(self, query):
        
        self.messages.append({"role": "user", "content": query})

        for _ in range(self.MAX_TOOL_CALLS):
            response = self.client.chat(model=self.model, messages=self.messages, tools = self.tool_schemas, options={"num_ctx": 2048})
            self.messages.append(response.message)

            if not response.message.tool_calls:
                return response.message.content

            for call in response.message.tool_calls:
                name = call.function.name
                args = call.function.arguments or {}
                print(f"Tool requested: [{name} ({args})]")

                if name not in self.tools:
                    result = {"ok": False, "reason": "Unknown tool called"}
                else:
                    allowed = self.tool_props[name]
                    ignored = [k for k in args if k not in allowed]
                    args = {k: v for k, v in args.items() if k in allowed}  
                    
                    try:
                        result = self.tools[name](**args)
                        print(result)
                    except Exception as e:
                        result = {"ok": False, "reason": str(e)}
                        print("Tool error:", e)
                    if ignored and isinstance(result, dict):    
                        result = {**result, "ignored_arguments": ignored}
                
                self.messages.append({
                    "role": "tool",
                    "content": json.dumps(result),
                    "tool_name": name,
                })
        return "Sorry, this request could not be fulfilled."

    def get_tool_schemas(self) -> list:
        return [self.GET_RADIO_STATE, self.TUNE_RADIO, self.SET_MODE, self.SET_POWER]
    
    def get_radio_state(self):
       return {
           "mode": self.station.rig.get_mode(), 
           "frequency": self.station.rig.get_freq() / 1000000, 
           "power_w": round(self.station.current_power_w()),
           "license_class": self.station.license_class
        }

    def tune_radio(self, freq_mhz):
        try:
            freq = parse_frequency(str(freq_mhz))
        except ValueError:
            return {"ok": False, "reason": f"Invalid frequency received, got {freq_mhz}!"}
        self.station.tune(freq)
        return {"frequency": self.station.rig.get_freq() / 1000000}

    def set_mode(self, mode):
        self.station.set_mode(mode)
        return {"mode": self.station.rig.get_mode()}
    def set_power(self, powerw):
        try:
            powerw = int(powerw)
        except ValueError:
            return {"ok": False, "reason": f"Proposed power {powerw} is not a number."}
        if powerw > self.station.max_power_w:
            return {"ok": False, "reason": f"Proposed power exceeds rigs maximum power of {self.station.max_power_w}W."}
        self.station.set_power_pct((powerw / self.station.max_power_w) * 100)
        return {"power": self.station.current_power_w()}
    
if __name__ == "__main__":
    from testing.fake_station import FakeRig
    rig = FakeRig()
    station = Station(rig, LicenseClass.GENERAL)
    agent = Agent(station, "llama3.2:3b")
    print(agent.ask("What frequency am I on right now?"))
    print(agent.ask("Tune to 14.260.000 MHz"))
    print(agent.ask("Set the mode to PKTUSB"))
    print(agent.ask("Set the power to 5000 watts"))