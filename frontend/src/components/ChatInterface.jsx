import React, { useState, useEffect, useRef } from 'react';

const ChatInterface = () => {
    const [runId, setRunId] = useState(null);
    const [status, setStatus] = useState('Idle');
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [runs, setRuns] = useState([]);
    const [port, setPort] = useState(3000);
    const messagesEndRef = useRef(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    useEffect(() => {
        fetchRuns();
    }, []);

    const fetchRuns = async () => {
        try {
            const res = await fetch('/api/list_runs');
            const data = await res.json();
            setRuns(data.runs || []);
        } catch (error) {
            console.error("Error fetching runs:", error);
        }
    };

    useEffect(() => {
        let interval;
        if (runId) {
            fetchStatus();
            interval = setInterval(fetchStatus, 1000);
        }
        return () => clearInterval(interval);
    }, [runId]);

    const fetchStatus = async () => {
        if (!runId) return;
        try {
            const res = await fetch(`/api/run/${runId}`);
            if (res.status === 404) return;
            const data = await res.json();
            setStatus(data.status);
            setMessages(data.messages || []);
            if (data.port) setPort(data.port);
        } catch (error) {
            console.error("Polling error:", error);
        }
    };

    const startRun = async () => {
        setIsLoading(true);
        setStatus('Starting...');
        try {
            const res = await fetch('/api/start_run', { method: 'POST' });
            const data = await res.json();
            if (data.run_id) {
                setRunId(data.run_id);
                if (data.port) setPort(data.port);
                setStatus('PAUSED'); 
                setMessages([]);
                fetchRuns();
            }
        } catch (error) {
            alert("Error starting run: " + error);
            setStatus('Error');
        } finally {
            setIsLoading(false);
        }
    };

    const pauseRun = async () => {
        if (!runId) return;
        try {
            await fetch(`/api/run/${runId}/pause`, { method: 'POST' });
            setStatus('PAUSED'); 
        } catch (error) {
            console.error("Pause error:", error);
        }
    };

    const resumeRun = async () => {
        if (!runId) return;
        try {
            await fetch(`/api/run/${runId}/resume`, { method: 'POST' });
            setStatus('RUNNING'); 
        } catch (error) {
            console.error("Resume error:", error);
        }
    };

    const stopRun = async () => {
        if (!runId) return;
        if (!confirm("Are you sure you want to stop the server?")) return;
        try {
            await fetch(`/api/run/${runId}/stop`, { method: 'POST' });
            setStatus('STOPPED'); 
        } catch (error) {
            console.error("Stop error:", error);
        }
    };

    const killDocker = async () => {
        if (!confirm("Are you sure you want to kill all Docker containers? The backend server will remain running.")) return;
        try {
            await fetch('/api/kill_docker', { method: 'POST' });
            setStatus('DOCKER_KILLED');
            alert("All Docker containers have been stopped.");
        } catch (error) {
            console.error("Kill Docker error:", error);
        }
    };

    const loadRun = (id) => {
        setRunId(id);
        setStatus('Loading...');
        setMessages([]);
    };

    const sendMessage = async () => {
        if (!input.trim() || !runId) return;
        const currentInput = input;
        setInput('');
        setMessages(prev => [...prev, { role: 'user', content: currentInput }]);
        try {
            await fetch(`/api/run/${runId}/message`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: currentInput })
            });
        } catch (error) {
            console.error("Send error:", error);
            alert("Failed to send message");
        }
    };

    const handleKeyPress = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
            e.preventDefault();
            sendMessage();
        }
    };

    return (
        <div style={{ display: 'flex', height: '100vh', flexDirection: 'column' }}>
            <div style={{ padding: '10px 20px', borderBottom: '1px solid #ccc', display: 'flex', justifyContent: 'space-between', alignItems: 'center', backgroundColor: '#f8f9fa' }}>
                <h2 style={{ margin: 0 }}>AI Agent Workspace</h2>
                <div style={{ display: 'flex', alignItems: 'center', gap: '15px' }}>
                    <span style={{ 
                        padding: '4px 8px', 
                        borderRadius: '4px', 
                        backgroundColor: status === 'RUNNING' ? '#e6fffa' : (status === 'PAUSED' ? '#fffaf0' : '#edf2f7'),
                        color: status === 'RUNNING' ? '#2c7a7b' : (status === 'PAUSED' ? '#c05621' : '#4a5568'),
                        fontWeight: 'bold',
                        fontSize: '0.9rem'
                    }}>
                        Status: {status}
                    </span>
                    {status === 'RUNNING' && (
                        <button 
                            onClick={pauseRun} 
                            style={{ padding: '8px 16px', cursor: 'pointer', backgroundColor: '#ed8936', color: 'white', border: 'none', borderRadius: '4px' }}
                        >
                            Pause
                        </button>
                    )}
                    {(status === 'PAUSED' || status === 'started') && (
                        <button 
                            onClick={resumeRun} 
                            style={{ padding: '8px 16px', cursor: 'pointer', backgroundColor: '#48bb78', color: 'white', border: 'none', borderRadius: '4px' }}
                        >
                            Resume
                        </button>
                    )}
                    {['RUNNING', 'PAUSED', 'started', 'FINISHED'].includes(status) && (
                        <button 
                            onClick={stopRun} 
                            style={{ padding: '8px 16px', cursor: 'pointer', backgroundColor: '#e53e3e', color: 'white', border: 'none', borderRadius: '4px' }}
                        >
                            Stop Server
                        </button>
                    )}
                    <button 
                        onClick={startRun} 
                        disabled={isLoading}
                        style={{ padding: '8px 16px', cursor: 'pointer', backgroundColor: '#3182ce', color: 'white', border: 'none', borderRadius: '4px' }}
                    >
                        + New Run
                    </button>
                    <button 
                        onClick={killDocker} 
                        style={{ padding: '8px 16px', cursor: 'pointer', backgroundColor: '#e53e3e', color: 'white', border: 'none', borderRadius: '4px' }}
                    >
                        Kill Docker
                    </button>
                </div>
            </div>

            <div style={{ display: 'flex', flex: 1, overflow: 'hidden' }}>
                <div style={{ width: '200px', borderRight: '1px solid #ddd', backgroundColor: '#f7fafc', overflowY: 'auto', display: 'flex', flexDirection: 'column' }}>
                    <div style={{ padding: '10px', fontWeight: 'bold', borderBottom: '1px solid #eee' }}>History</div>
                    {runs.map(run => (
                        <div 
                            key={run.run_id} 
                            onClick={() => loadRun(run.run_id)}
                            style={{ 
                                padding: '10px', 
                                borderBottom: '1px solid #eee', 
                                cursor: 'pointer',
                                backgroundColor: run.run_id === runId ? '#e2e8f0' : 'transparent',
                                fontSize: '0.9rem'
                            }}
                        >
                            <div style={{ fontWeight: '500', marginBottom: '4px' }}>
                                {new Date(run.timestamp * 1000).toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'})}
                            </div>
                            <div style={{ color: '#718096', fontSize: '0.8rem', whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>
                                {run.last_message || "New Run"}
                            </div>
                        </div>
                    ))}
                </div>

                <div style={{ flex: 1, display: 'flex', flexDirection: 'column', backgroundColor: '#edf2f7', borderRight: '1px solid #ccc' }}>
                    <div style={{ padding: '10px', borderBottom: '1px solid #ccc', backgroundColor: '#e2e8f0', display: 'flex', justifyContent: 'space-between' }}>
                        <strong>Website Preview (Port: {port})</strong>
                        <a href={`http://localhost:${port}`} target="_blank" rel="noreferrer" style={{ fontSize: '0.9rem', color: '#3182ce' }}>Open in new tab ↗</a>
                    </div>
                    <div style={{ flex: 1, position: 'relative' }}>
                        <iframe 
                            src={`http://localhost:${port}`} 
                            title="Website Preview" 
                            style={{ width: '100%', height: '100%', border: 'none' }}
                            sandbox="allow-scripts allow-same-origin allow-forms"
                        />
                    </div>
                </div>

                <div style={{ width: '35%', display: 'flex', flexDirection: 'column', backgroundColor: '#fff' }}>
                    <div style={{ flex: 1, overflowY: 'auto', padding: '20px' }}>
                        {!runId && <div style={{ color: '#aaa', textAlign: 'center', marginTop: '20px' }}>Select a run or start a new one.</div>}
                        {messages.map((msg, idx) => (
                            <div key={idx} style={{ 
                                marginBottom: '15px', 
                                alignSelf: msg.role === 'user' ? 'flex-end' : 'flex-start',
                                maxWidth: '90%'
                            }}>
                                <div style={{ 
                                    fontWeight: 'bold', 
                                    fontSize: '0.8rem', 
                                    marginBottom: '4px', 
                                    color: msg.role === 'user' ? '#2b6cb0' : (msg.role === 'tool' ? '#d69e2e' : '#2f855a')
                                }}>
                                    {msg.role === 'tool' ? `Tool: ${msg.name}` : msg.role.toUpperCase()}
                                </div>
                                <div style={{ 
                                    padding: '10px', 
                                    borderRadius: '8px', 
                                    backgroundColor: msg.role === 'user' ? '#ebf8ff' : (msg.role === 'tool' ? '#fffff0' : '#f0fff4'),
                                    border: '1px solid',
                                    borderColor: msg.role === 'user' ? '#bee3f8' : (msg.role === 'tool' ? '#fefcbf' : '#c6f6d5'),
                                    whiteSpace: 'pre-wrap',
                                    fontFamily: msg.role === 'tool' ? 'monospace' : 'inherit',
                                    fontSize: msg.role === 'tool' ? '0.85rem' : '1rem'
                                }}>
                                    {msg.content}
                                </div>
                            </div>
                        ))}
                        <div ref={messagesEndRef} />
                    </div>
                    
                    <div style={{ padding: '20px', borderTop: '1px solid #eee', backgroundColor: '#f8f9fa' }}>
                        <div style={{ display: 'flex', gap: '10px' }}>
                            <input 
                                type="text" 
                                value={input}
                                onChange={(e) => setInput(e.target.value)}
                                onKeyPress={handleKeyPress}
                                placeholder="Type your instruction..."
                                disabled={!runId}
                                style={{ flex: 1, padding: '10px', borderRadius: '4px', border: '1px solid #ccc' }}
                            />
                            <button 
                                onClick={sendMessage}
                                disabled={!runId}
                                style={{ padding: '10px 20px', backgroundColor: '#38a169', color: 'white', border: 'none', borderRadius: '4px', cursor: 'pointer' }}
                            >
                                Send
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default ChatInterface;
