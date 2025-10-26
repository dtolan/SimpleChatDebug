# SimpleChatDebug
Simple chat program to debug proxy services

## Ollama Chat GUI

A Python-based GUI application for interacting with Ollama backends. Features include backend selection, model switching, and a chat interface similar to the standard Ollama web UI.

### Features

- Select from multiple Ollama backend instances (ports 11434, 11435, or custom)
- Switch between available models via dropdown menu
- Real-time streaming chat responses
- Conversation history management
- Clean and intuitive interface

### Prerequisites

- Python 3.6 or higher
- Ollama installed and running
- At least one Ollama model pulled (e.g., `ollama pull llama2`)

### Installation

1. Install required dependencies:
```bash
pip install -r requirements.txt
```

2. Make sure Ollama is running:
```bash
ollama serve
```

### Usage

Run the application:
```bash
python ollama_chat_gui.py
```

Or on Unix-based systems:
```bash
./ollama_chat_gui.py
```

### Interface Guide

- **Backend dropdown**: Select which Ollama instance to connect to (default: localhost:11434)
- **Model dropdown**: Choose from available models on the selected backend
- **Refresh Models button**: Reload the list of available models
- **Clear Chat button**: Clear conversation history and start fresh
- **Message input**: Type your message (use Ctrl+Enter to send)
- **Send button**: Submit your message to the model

### Configuring Backends

To add or modify backends, edit the `backends` dictionary in [ollama_chat_gui.py](ollama_chat_gui.py):

```python
self.backends = {
    "Local (11434)": "http://localhost:11434",
    "Local (11435)": "http://localhost:11435",
    "Remote Server": "http://your-server:11434",
}
```

### Troubleshooting

- **No models available**: Make sure you have pulled at least one model using `ollama pull <model-name>`
- **Connection error**: Verify that Ollama is running and accessible at the specified backend URL
- **Port already in use**: If running multiple Ollama instances, ensure they're on different ports
