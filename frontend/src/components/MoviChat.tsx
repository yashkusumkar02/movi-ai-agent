import { useState, useEffect, useRef } from 'react';
import { apiClient, ChatMessage } from '../api/client';

interface MoviChatProps {
  currentPage: string;
}

interface Message {
  sender: 'user' | 'agent';
  text: string;
}

// Web Speech API types
declare global {
  interface Window {
    SpeechRecognition: typeof SpeechRecognition;
    webkitSpeechRecognition: typeof SpeechRecognition;
  }
}

interface SpeechRecognitionEvent extends Event {
  results: SpeechRecognitionResultList;
  resultIndex: number;
}

interface SpeechRecognitionResultList {
  length: number;
  item(index: number): SpeechRecognitionResult;
  [index: number]: SpeechRecognitionResult;
}

interface SpeechRecognitionResult {
  length: number;
  item(index: number): SpeechRecognitionAlternative;
  [index: number]: SpeechRecognitionAlternative;
  isFinal: boolean;
}

interface SpeechRecognitionAlternative {
  transcript: string;
  confidence: number;
}

interface SpeechRecognition extends EventTarget {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  start(): void;
  stop(): void;
  abort(): void;
  onresult: ((event: SpeechRecognitionEvent) => void) | null;
  onerror: ((event: Event) => void) | null;
  onend: (() => void) | null;
}

declare const SpeechRecognition: {
  prototype: SpeechRecognition;
  new(): SpeechRecognition;
};

export default function MoviChat({ currentPage }: MoviChatProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputText, setInputText] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [speakEnabled, setSpeakEnabled] = useState(false);
  const [isSpeechAvailable, setIsSpeechAvailable] = useState(false);
  const [isUploadingImage, setIsUploadingImage] = useState(false);
  const [sessionId, setSessionId] = useState<string | null>(null); // Track confirmation session
  const recognitionRef = useRef<SpeechRecognition | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  useEffect(() => {
    // Check if Web Speech API is available
    const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (SpeechRecognitionAPI && window.speechSynthesis) {
      setIsSpeechAvailable(true);
    }
  }, []);

  const startListening = () => {
    const SpeechRecognitionAPI = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognitionAPI) return;

    const recognition = new SpeechRecognitionAPI();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'en-US';

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      const transcript = event.results[0][0].transcript;
      setInputText(transcript);
    };

    recognition.onerror = (event: Event) => {
      console.error('Speech recognition error:', event);
      setIsListening(false);
    };

    recognition.onend = () => {
      setIsListening(false);
    };

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  };

  const stopListening = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      setIsListening(false);
    }
  };

  const speakText = (text: string) => {
    if (!speakEnabled || !window.speechSynthesis) return;

    // Cancel any ongoing speech
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.0;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    window.speechSynthesis.speak(utterance);
  };

  const handleSendMessage = async () => {
    if (!inputText.trim()) return;

    const userMessage = inputText;
    setMessages((prev) => [...prev, { sender: 'user', text: userMessage }]);
    setInputText('');
    setIsLoading(true);

    try {
      const chatMessage: ChatMessage = {
        text: userMessage,
        currentPage,
        sessionId: sessionId || undefined, // Include sessionId if exists
      };
      
      const response = await apiClient.sendChatMessage(chatMessage);
      setMessages((prev) => [...prev, { sender: 'agent', text: response.reply }]);
      
      // Update session ID if awaiting confirmation, clear if complete
      if (response.sessionId) {
        setSessionId(response.sessionId);
      } else {
        setSessionId(null);
      }
      
      // Speak the agent's reply if speak is enabled
      speakText(response.reply);
    } catch (error) {
      const errorMessage = 'Error: Could not reach agent';
      setMessages((prev) => [...prev, { sender: 'agent', text: errorMessage }]);
      speakText(errorMessage);
      setSessionId(null); // Clear session on error
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  const handleImageUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setIsUploadingImage(true);
    setMessages((prev) => [...prev, { sender: 'user', text: '📸 Uploaded screenshot' }]);

    try {
      const formData = new FormData();
      formData.append('file', file);

      const response = await fetch('http://localhost:8000/agent/vision', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        throw new Error('Upload failed');
      }

      const data = await response.json();
      setMessages((prev) => [...prev, { sender: 'agent', text: data.reply }]);
      
      // Handle session ID for confirmation workflows
      if (data.sessionId) {
        setSessionId(data.sessionId);
      } else {
        setSessionId(null);
      }
      
      speakText(data.reply);
    } catch (error) {
      const errorMessage = 'Error: Could not process image';
      setMessages((prev) => [...prev, { sender: 'agent', text: errorMessage }]);
      speakText(errorMessage);
    } finally {
      setIsUploadingImage(false);
      // Reset file input
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    }
  };

  const triggerFileUpload = () => {
    fileInputRef.current?.click();
  };

  return (
    <>
      {/* Chat Toggle Button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          className="fixed bottom-4 right-4 bg-blue-600 text-white px-4 py-3 rounded-full shadow-lg hover:bg-blue-700 transition"
        >
          💬 Chat
        </button>
      )}

      {/* Chat Box */}
      {isOpen && (
        <div className="fixed bottom-4 right-4 w-96 h-[500px] bg-white border border-gray-300 rounded-lg shadow-xl flex flex-col">
          {/* Header */}
          <div className="bg-blue-600 text-white px-4 py-3 rounded-t-lg flex justify-between items-center">
            <span className="font-semibold">Movi Chat</span>
            <div className="flex items-center gap-2">
              {isSpeechAvailable && (
                <button
                  onClick={() => setSpeakEnabled(!speakEnabled)}
                  className={`px-2 py-1 text-xs rounded ${
                    speakEnabled ? 'bg-green-500' : 'bg-gray-500'
                  } hover:opacity-80 transition`}
                  title={speakEnabled ? 'Speak enabled' : 'Speak disabled'}
                >
                  {speakEnabled ? '🔊 Speak' : '🔇 Mute'}
                </button>
              )}
              <button
                onClick={() => setIsOpen(false)}
                className="text-white hover:text-gray-200"
              >
                ✕
              </button>
            </div>
          </div>

          {/* Messages */}
          <div className="flex-1 overflow-y-auto p-4 space-y-2">
            {messages.length === 0 && (
              <div className="text-gray-400 text-sm text-center mt-4">
                Ask me anything about {currentPage}...
              </div>
            )}
            {messages.map((msg, idx) => (
              <div
                key={idx}
                className={`flex ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
              >
                <div
                  className={`max-w-[80%] px-3 py-2 rounded-lg ${
                    msg.sender === 'user'
                      ? 'bg-blue-600 text-white'
                      : 'bg-gray-200 text-gray-800'
                  }`}
                >
                  {msg.text}
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-gray-200 text-gray-800 px-3 py-2 rounded-lg">
                  Typing...
                </div>
              </div>
            )}
            {isUploadingImage && (
              <div className="flex justify-start">
                <div className="bg-gray-200 text-gray-800 px-3 py-2 rounded-lg">
                  Processing image...
                </div>
              </div>
            )}
          </div>

          {/* Input */}
          <div className="border-t border-gray-300 p-3">
            <div className="flex gap-2 mb-2">
              <input
                type="text"
                value={inputText}
                onChange={(e) => setInputText(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Type a message..."
                className="flex-1 px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:border-blue-500"
              />
            </div>
            <div className="flex gap-2">
              <button
                onClick={triggerFileUpload}
                disabled={isUploadingImage}
                className="px-3 py-2 bg-gray-200 text-gray-700 rounded-lg hover:bg-gray-300 disabled:bg-gray-400 transition"
                title="Upload screenshot"
              >
                📷
              </button>
              {isSpeechAvailable && (
                <button
                  onClick={isListening ? stopListening : startListening}
                  className={`px-3 py-2 rounded-lg transition ${
                    isListening
                      ? 'bg-red-500 text-white hover:bg-red-600'
                      : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                  }`}
                  title={isListening ? 'Stop listening' : 'Start voice input'}
                >
                  {isListening ? '🔴' : '🎤'}
                </button>
              )}
              <button
                onClick={handleSendMessage}
                disabled={isLoading || !inputText.trim()}
                className="flex-1 bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 disabled:bg-gray-400 transition"
              >
                Send
              </button>
            </div>
            {/* Hidden file input */}
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleImageUpload}
              className="hidden"
            />
          </div>
        </div>
      )}
    </>
  );
}
