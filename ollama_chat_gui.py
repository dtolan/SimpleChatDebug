#!/usr/bin/env python3
"""
Ollama Chat GUI - A simple chat interface for Ollama backends
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox
import requests
import json
import threading
import yaml
import os
from datetime import datetime
from typing import List, Dict

class OllamaChatGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Ollama Chat Interface")
        self.root.geometry("800x600")

        # Load backends from external YAML file
        self.backends = self.load_backends_from_yaml()

        # Current state
        self.current_backend = list(self.backends.keys())[0]
        self.current_model = None
        self.available_models = []
        self.conversation_history = []

        self.setup_ui()
        self.refresh_models()

    def load_backends_from_yaml(self):
        """Load backend configurations from destination.yaml file"""
        yaml_file = "destination.yaml"
        
        # Default backends in case file doesn't exist or has errors
        default_backends = {
            "Local (11434)": {
                "url": "http://localhost:11434"
            },
            "Local (11435)": {
                "url": "http://localhost:11435"
            },
            "Custom": {
                "url": "http://localhost:11434"
            }
        }
        
        try:
            if os.path.exists(yaml_file):
                with open(yaml_file, 'r') as f:
                    data = yaml.safe_load(f)
                    if data and 'backends' in data:
                        backends = data['backends']
                        # Normalize backend format - support both old string format and new dict format
                        normalized = {}
                        for name, config in backends.items():
                            if isinstance(config, str):
                                # Old format: just a URL string
                                normalized[name] = {"url": config}
                            elif isinstance(config, dict):
                                # New format: dict with url and optional key
                                if 'url' not in config:
                                    print(f"Warning: Backend '{name}' missing 'url', skipping")
                                    continue
                                normalized[name] = config
                            else:
                                print(f"Warning: Backend '{name}' has invalid format, skipping")
                                continue
                        return normalized if normalized else default_backends
                    else:
                        print(f"Warning: 'backends' key not found in {yaml_file}, using defaults")
                        return default_backends
            else:
                print(f"Warning: {yaml_file} not found, using default backends")
                return default_backends
        except Exception as e:
            print(f"Error loading {yaml_file}: {e}, using default backends")
            return default_backends

    def get_backend_url(self, backend_name: str) -> str:
        """Get the URL for a backend"""
        backend = self.backends.get(backend_name, {})
        return backend.get('url', '')

    def get_backend_key(self, backend_name: str) -> str:
        """Get the API key for a backend (if any)"""
        backend = self.backends.get(backend_name, {})
        return backend.get('key', '')

    def get_auth_headers(self, backend_name: str) -> dict:
        """Get authentication headers for a backend"""
        headers = {"Content-Type": "application/json"}
        api_key = self.get_backend_key(backend_name)
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        return headers

    def setup_ui(self):
        """Setup the user interface"""
        # Top frame for backend and model selection
        top_frame = ttk.Frame(self.root, padding="10")
        top_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), padx=5, pady=5)

        # Backend selection
        ttk.Label(top_frame, text="Backend:").grid(row=0, column=0, sticky=tk.W, padx=5)
        self.backend_var = tk.StringVar()
        self.backend_combo = ttk.Combobox(
            top_frame,
            textvariable=self.backend_var,
            values=list(self.backends.keys()),
            state="readonly",
            width=20
        )
        self.backend_combo.grid(row=0, column=1, sticky=(tk.W, tk.E), padx=5)
        self.backend_combo.current(0)
        self.backend_combo.bind("<<ComboboxSelected>>", self.on_backend_change)

        # Model selection
        ttk.Label(top_frame, text="Model:").grid(row=0, column=2, sticky=tk.W, padx=5)
        self.model_var = tk.StringVar()
        self.model_combo = ttk.Combobox(
            top_frame,
            textvariable=self.model_var,
            state="readonly",
            width=30
        )
        self.model_combo.grid(row=0, column=3, sticky=(tk.W, tk.E), padx=5)
        self.model_combo.bind("<<ComboboxSelected>>", self.on_model_change)

        # Refresh button
        self.refresh_btn = ttk.Button(top_frame, text="Refresh Models", command=self.refresh_models)
        self.refresh_btn.grid(row=0, column=4, padx=5)

        # Clear chat button
        self.clear_btn = ttk.Button(top_frame, text="Clear Chat", command=self.clear_chat)
        self.clear_btn.grid(row=0, column=5, padx=5)

        top_frame.columnconfigure(3, weight=1)

        # Chat display area
        chat_frame = ttk.Frame(self.root, padding="10")
        chat_frame.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        self.chat_display = scrolledtext.ScrolledText(
            chat_frame,
            wrap=tk.WORD,
            width=80,
            height=25,
            font=("Arial", 10),
            state=tk.DISABLED
        )
        self.chat_display.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure tags for different message types
        self.chat_display.tag_config("user", foreground="#0066cc", font=("Arial", 10, "bold"))
        self.chat_display.tag_config("assistant", foreground="#009900", font=("Arial", 10, "bold"))
        self.chat_display.tag_config("system", foreground="#cc0000", font=("Arial", 9, "italic"))

        chat_frame.rowconfigure(0, weight=1)
        chat_frame.columnconfigure(0, weight=1)

        # Input area
        input_frame = ttk.Frame(self.root, padding="10")
        input_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), padx=5, pady=5)

        ttk.Label(input_frame, text="Message:").grid(row=0, column=0, sticky=tk.W, padx=5)

        self.input_text = tk.Text(input_frame, height=3, width=70, font=("Arial", 10))
        self.input_text.grid(row=1, column=0, sticky=(tk.W, tk.E), padx=5, pady=5)
        self.input_text.bind("<Control-Return>", lambda e: self.send_message())

        self.send_btn = ttk.Button(input_frame, text="Send", command=self.send_message)
        self.send_btn.grid(row=1, column=1, padx=5, pady=5)

        input_frame.columnconfigure(0, weight=1)

        # HTTP Log area
        log_frame = ttk.LabelFrame(self.root, text="HTTP Request/Response Log", padding="10")
        log_frame.grid(row=3, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=5, pady=5)

        # Add clear log button
        clear_log_btn = ttk.Button(log_frame, text="Clear Log", command=self.clear_log)
        clear_log_btn.grid(row=0, column=0, sticky=tk.W, padx=5, pady=5)

        self.log_display = scrolledtext.ScrolledText(
            log_frame,
            wrap=tk.WORD,
            width=80,
            height=10,
            font=("Courier", 9),
            state=tk.DISABLED
        )
        self.log_display.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure tags for log display
        self.log_display.tag_config("request", foreground="#0066cc", font=("Courier", 9, "bold"))
        self.log_display.tag_config("response", foreground="#009900", font=("Courier", 9, "bold"))
        self.log_display.tag_config("error", foreground="#cc0000", font=("Courier", 9, "bold"))
        self.log_display.tag_config("timestamp", foreground="#666666", font=("Courier", 8, "italic"))

        log_frame.rowconfigure(1, weight=1)
        log_frame.columnconfigure(0, weight=1)

        # Status bar
        self.status_var = tk.StringVar()
        self.status_var.set("Ready")
        status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_bar.grid(row=4, column=0, sticky=(tk.W, tk.E))

        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)
        self.root.rowconfigure(3, weight=1)

    def append_to_chat(self, message: str, tag: str = None):
        """Append a message to the chat display"""
        self.chat_display.config(state=tk.NORMAL)
        if tag:
            self.chat_display.insert(tk.END, message, tag)
        else:
            self.chat_display.insert(tk.END, message)
        self.chat_display.insert(tk.END, "\n")
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)

    def clear_chat(self):
        """Clear the chat history"""
        self.conversation_history = []
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.delete(1.0, tk.END)
        self.chat_display.config(state=tk.DISABLED)
        self.append_to_chat("Chat cleared. Starting new conversation.", "system")

    def clear_log(self):
        """Clear the HTTP log"""
        self.log_display.config(state=tk.NORMAL)
        self.log_display.delete(1.0, tk.END)
        self.log_display.config(state=tk.DISABLED)

    def log_http(self, message: str, tag: str = None):
        """Append a message to the HTTP log display"""
        self.log_display.config(state=tk.NORMAL)
        if tag:
            self.log_display.insert(tk.END, message, tag)
        else:
            self.log_display.insert(tk.END, message)
        self.log_display.insert(tk.END, "\n")
        self.log_display.see(tk.END)
        self.log_display.config(state=tk.DISABLED)

    def log_request(self, method: str, url: str, headers: dict, body: dict = None):
        """Log HTTP request details"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_http(f"[{timestamp}] ", "timestamp")
        self.log_http(f"REQUEST: {method} {url}", "request")
        self.log_http("Headers:")
        for key, value in headers.items():
            self.log_http(f"  {key}: {value}")
        if body:
            self.log_http("Body:")
            self.log_http(f"  {json.dumps(body, indent=2)}")
        self.log_http("-" * 80)

    def log_response(self, status_code: int, headers: dict, body: str = None, is_error: bool = False):
        """Log HTTP response details"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_http(f"[{timestamp}] ", "timestamp")
        tag = "error" if is_error else "response"
        self.log_http(f"RESPONSE: Status {status_code}", tag)
        self.log_http("Headers:")
        for key, value in headers.items():
            self.log_http(f"  {key}: {value}")
        if body:
            self.log_http("Body:")
            # Truncate very long responses
            if len(body) > 1000:
                self.log_http(f"  {body[:1000]}... (truncated)")
            else:
                self.log_http(f"  {body}")
        self.log_http("=" * 80)
        self.log_http("")

    def on_backend_change(self, event=None):
        """Handle backend selection change"""
        backend_name = self.backend_var.get()
        self.current_backend = backend_name
        backend_url = self.get_backend_url(backend_name)
        self.status_var.set(f"Switched to backend: {backend_url}")
        self.refresh_models()

    def on_model_change(self, event=None):
        """Handle model selection change"""
        self.current_model = self.model_var.get()
        self.status_var.set(f"Selected model: {self.current_model}")
        self.append_to_chat(f"Switched to model: {self.current_model}", "system")

    def refresh_models(self):
        """Fetch available models from the current backend"""
        self.status_var.set("Fetching models...")
        threading.Thread(target=self._fetch_models, daemon=True).start()

    def _fetch_models(self):
        """Fetch models in a background thread"""
        try:
            backend_url = self.get_backend_url(self.current_backend)
            url = f"{backend_url}/api/tags"
            headers = self.get_auth_headers(self.current_backend)
            
            # Log request
            self.root.after(0, lambda: self.log_request("GET", url, headers))
            
            response = requests.get(url, headers=headers, timeout=5)
            
            # Log response
            response_headers = dict(response.headers)
            response_body = response.text
            self.root.after(0, lambda: self.log_response(
                response.status_code,
                response_headers,
                response_body,
                is_error=not response.ok
            ))
            
            response.raise_for_status()
            data = response.json()

            self.available_models = [model['name'] for model in data.get('models', [])]

            # Update UI in main thread
            self.root.after(0, self._update_model_list)

        except requests.exceptions.ConnectionError:
            backend_url = self.get_backend_url(self.current_backend)
            self.root.after(0, lambda: self.status_var.set("Error: Could not connect to backend"))
            self.root.after(0, lambda: self.log_http("ERROR: Connection failed", "error"))
            self.root.after(0, lambda: messagebox.showerror(
                "Connection Error",
                f"Could not connect to {backend_url}\n\nMake sure Ollama is running."
            ))
        except Exception as e:
            self.root.after(0, lambda: self.status_var.set(f"Error: {str(e)}"))
            self.root.after(0, lambda: self.log_http(f"ERROR: {str(e)}", "error"))
            self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to fetch models: {str(e)}"))

    def _update_model_list(self):
        """Update the model dropdown list"""
        if self.available_models:
            self.model_combo['values'] = self.available_models
            if not self.current_model or self.current_model not in self.available_models:
                self.model_combo.current(0)
                self.current_model = self.available_models[0]
                self.model_var.set(self.current_model)
            self.status_var.set(f"Loaded {len(self.available_models)} models")
        else:
            self.model_combo['values'] = []
            self.status_var.set("No models available")
            messagebox.showwarning("No Models", "No models found. Please pull a model first using 'ollama pull <model>'")

    def send_message(self):
        """Send a message to the Ollama backend"""
        user_message = self.input_text.get(1.0, tk.END).strip()

        if not user_message:
            return

        if not self.current_model:
            messagebox.showwarning("No Model", "Please select a model first")
            return

        # Clear input
        self.input_text.delete(1.0, tk.END)

        # Display user message
        self.append_to_chat(f"You: ", "user")
        self.append_to_chat(user_message)
        self.append_to_chat("")

        # Add to conversation history
        self.conversation_history.append({
            "role": "user",
            "content": user_message
        })

        # Disable send button while processing
        self.send_btn.config(state=tk.DISABLED)
        self.status_var.set("Generating response...")

        # Send request in background thread
        threading.Thread(
            target=self._send_chat_request,
            args=(user_message,),
            daemon=True
        ).start()

    def _send_chat_request(self, user_message: str):
        """Send chat request to Ollama in background thread"""
        try:
            backend_url = self.get_backend_url(self.current_backend)
            url = f"{backend_url}/api/chat"
            payload = {
                "model": self.current_model,
                "messages": self.conversation_history,
                "stream": True
            }
            headers = self.get_auth_headers(self.current_backend)

            # Log request
            self.root.after(0, lambda: self.log_request("POST", url, headers, payload))

            response = requests.post(url, json=payload, headers=headers, stream=True, timeout=120)
            
            # Log response headers
            response_headers = dict(response.headers)
            self.root.after(0, lambda: self.log_response(
                response.status_code,
                response_headers,
                "Streaming response...",
                is_error=not response.ok
            ))
            
            response.raise_for_status()

            # Display assistant label
            self.root.after(0, lambda: self.append_to_chat("Assistant: ", "assistant"))

            full_response = ""
            response_chunks = []
            for line in response.iter_lines():
                if line:
                    data = json.loads(line.decode('utf-8'))
                    response_chunks.append(data)
                    if 'message' in data:
                        content = data['message'].get('content', '')
                        if content:
                            full_response += content
                            # Update chat display with streaming response
                            self.root.after(0, lambda c=content: self._append_response_chunk(c))

                    if data.get('done', False):
                        break

            # Log final response body (summary)
            response_summary = {
                "total_chunks": len(response_chunks),
                "response_length": len(full_response),
                "final_chunk": response_chunks[-1] if response_chunks else None
            }
            self.root.after(0, lambda: self.log_http(f"Response Summary: {json.dumps(response_summary, indent=2)}"))
            self.root.after(0, lambda: self.log_http("=" * 80))
            self.root.after(0, lambda: self.log_http(""))

            # Add assistant response to history
            self.conversation_history.append({
                "role": "assistant",
                "content": full_response
            })

            self.root.after(0, lambda: self.append_to_chat(""))
            self.root.after(0, lambda: self.status_var.set("Ready"))

        except requests.exceptions.ConnectionError:
            self.root.after(0, lambda: self.append_to_chat("Error: Could not connect to backend", "system"))
            self.root.after(0, lambda: self.status_var.set("Connection error"))
            self.root.after(0, lambda: self.log_http("ERROR: Connection failed", "error"))
        except Exception as e:
            self.root.after(0, lambda: self.append_to_chat(f"Error: {str(e)}", "system"))
            self.root.after(0, lambda: self.status_var.set(f"Error: {str(e)}"))
            self.root.after(0, lambda: self.log_http(f"ERROR: {str(e)}", "error"))
        finally:
            self.root.after(0, lambda: self.send_btn.config(state=tk.NORMAL))

    def _append_response_chunk(self, chunk: str):
        """Append a chunk of the streaming response"""
        self.chat_display.config(state=tk.NORMAL)
        self.chat_display.insert(tk.END, chunk)
        self.chat_display.see(tk.END)
        self.chat_display.config(state=tk.DISABLED)


def main():
    root = tk.Tk()
    app = OllamaChatGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
