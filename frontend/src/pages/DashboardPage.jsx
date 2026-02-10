import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_URL = 'http://localhost:8000/api'

function DashboardPage() {
    const navigate = useNavigate()
    const [teamId, setTeamId] = useState(null)
    const [teamName, setTeamName] = useState('')
    const [bot, setBot] = useState(null)
    const [botName, setBotName] = useState('')
    const [githubUrl, setGithubUrl] = useState('')
    const [githubBranch, setGithubBranch] = useState('main')
    const [webhookUrl, setWebhookUrl] = useState('')
    const [botMode, setBotMode] = useState('github') // 'github' or 'webhook'
    const [loading, setLoading] = useState(true)
    const [saving, setSaving] = useState(false)
    const [pulling, setPulling] = useState(false)
    const [message, setMessage] = useState({ type: '', text: '' })
    const [codeFiles, setCodeFiles] = useState([])
    const [activeFile, setActiveFile] = useState(null)

    useEffect(() => {
        const storedTeamId = localStorage.getItem('teamId')
        const storedTeamName = localStorage.getItem('teamName')

        if (!storedTeamId) {
            navigate('/register')
            return
        }

        setTeamId(parseInt(storedTeamId))
        setTeamName(storedTeamName || 'Your Team')

        // Fetch existing bot if any
        fetchBot(parseInt(storedTeamId))
    }, [navigate])

    const fetchBot = async (id) => {
        try {
            const response = await axios.get(`${API_URL}/bots/team/${id}`)
            setBot(response.data)
            setBotName(response.data.name)
            setBotMode(response.data.mode || 'github')
            if (response.data.mode === 'webhook') {
                setWebhookUrl(response.data.webhook_url || '')
            } else {
                setGithubUrl(response.data.github_url || '')
                setGithubBranch(response.data.github_branch || 'main')
            }

            // Fetch code files if bot exists and is github mode
            if (response.data.mode !== 'webhook') {
                fetchCodeFiles(response.data.id)
            }
        } catch (err) {
            // No bot yet, that's fine
            console.log('No bot found, create one')
        } finally {
            setLoading(false)
        }
    }

    const fetchCodeFiles = async (botId) => {
        try {
            const response = await axios.get(`${API_URL}/bots/${botId}/code`)
            setCodeFiles(response.data.files || [])
            if (response.data.files && response.data.files.length > 0) {
                setActiveFile(response.data.files[0].name)
            }
        } catch (err) {
            console.log('Could not fetch code files')
        }
    }

    const handleSaveBot = async () => {
        if (!botName.trim()) {
            setMessage({ type: 'error', text: 'Please enter a bot name' })
            return
        }

        const payload = {
            name: botName,
            mode: botMode
        }

        if (botMode === 'github') {
            if (!githubUrl.trim()) {
                setMessage({ type: 'error', text: 'Please enter a GitHub repository URL' })
                return
            }
            // Validate GitHub URL format
            if (!githubUrl.includes('github.com/')) {
                setMessage({ type: 'error', text: 'Please enter a valid GitHub URL (e.g., https://github.com/username/repo)' })
                return
            }
            payload.github_url = githubUrl
            payload.github_branch = githubBranch
        } else if (botMode === 'webhook') {
            if (!webhookUrl.trim()) {
                setMessage({ type: 'error', text: 'Please enter a Webhook URL' })
                return
            }
            // Basic URL validation
            try {
                new URL(webhookUrl)
            } catch (_) {
                setMessage({ type: 'error', text: 'Please enter a valid URL (e.g., https://api.mysite.com/bot)' })
                return
            }
            payload.webhook_url = webhookUrl
        }

        setSaving(true)
        setMessage({ type: '', text: '' })

        try {
            if (bot) {
                // Update existing bot
                await axios.put(`${API_URL}/bots/${bot.id}`, payload)
                setMessage({ type: 'success', text: 'Bot updated!' })
            } else {
                // Create new bot
                await axios.post(`${API_URL}/bots/?team_id=${teamId}`, payload)
                setMessage({ type: 'success', text: 'Bot created!' })
            }

            // Refresh bot data
            setTimeout(() => fetchBot(teamId), 1500)

        } catch (err) {
            setMessage({
                type: 'error',
                text: err.response?.data?.detail || 'Failed to save bot'
            })
        } finally {
            setSaving(false)
        }
    }

    const handlePullLatest = async () => {
        if (!bot) return

        setPulling(true)
        setMessage({ type: '', text: '' })

        try {
            const response = await axios.post(`${API_URL}/bots/${bot.id}/pull`)

            // Update code files from response
            if (response.data.files) {
                setCodeFiles(response.data.files)
                if (response.data.files.length > 0) {
                    setActiveFile(response.data.files[0].name)
                }
            }

            // Show result message
            const pullResult = response.data.pull_result
            if (pullResult?.success) {
                setMessage({ type: 'success', text: `✓ Code pulled successfully! ${pullResult.message || ''}` })
            } else {
                setMessage({ type: 'error', text: `Pull issue: ${pullResult?.message || 'Unknown error'}` })
            }

            // Refresh bot data
            setTimeout(() => fetchBot(teamId), 1000)

        } catch (err) {
            setMessage({
                type: 'error',
                text: err.response?.data?.detail || 'Failed to pull repository'
            })
        } finally {
            setPulling(false)
        }
    }

    if (loading) {
        return (
            <div className="page flex-center">
                <div className="animate-pulse text-primary">Loading...</div>
            </div>
        )
    }

    return (
        <div className="page">
            <div className="container">
                {/* Header */}
                <div className="flex" style={{ justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
                    <div>
                        <h2>Welcome, {teamName}!</h2>
                        <p>Team ID: {teamId}</p>
                    </div>
                    <div>
                        {bot ? (
                            <span className="status-badge active">✓ Bot Registered</span>
                        ) : (
                            <span className="status-badge pending">⚠ No Bot Created</span>
                        )}
                    </div>
                </div>

                {/* Message */}
                {message.text && (
                    <div className={`status-badge ${message.type}`} style={{
                        width: '100%',
                        justifyContent: 'center',
                        padding: '1rem',
                        marginBottom: '1rem'
                    }}>
                        {message.type === 'success' ? '✓' : '⚠️'} {message.text}
                    </div>
                )}

                {/* Bot Configuration */}
                <div className="card">
                    <h3>🤖 Your Bot</h3>
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>
                        Configure your AI bot. You can use a GitHub repository or a Webhook URL.
                    </p>

                    <div className="form-group">
                        <label className="form-label">Bot Name</label>
                        <input
                            type="text"
                            className="form-input"
                            placeholder="Enter a cool name for your bot"
                            value={botName}
                            onChange={(e) => setBotName(e.target.value)}
                        />
                    </div>

                    <div className="form-group">
                        <label className="form-label">Bot Mode</label>
                        <select
                            className="form-input"
                            value={botMode}
                            onChange={(e) => setBotMode(e.target.value)}
                        >
                            <option value="github">GitHub Repository</option>
                            <option value="webhook">Webhook URL</option>
                        </select>
                    </div>

                    {botMode === 'github' ? (
                        <>
                            <div className="form-group">
                                <label className="form-label">GitHub Repository URL</label>
                                <input
                                    type="text"
                                    className="form-input"
                                    placeholder="https://github.com/yourusername/your-bot-repo"
                                    value={githubUrl}
                                    onChange={(e) => setGithubUrl(e.target.value)}
                                />
                                <small style={{ color: 'var(--text-muted)', display: 'block', marginTop: '0.5rem' }}>
                                    Your repo must have a <code>bot.py</code> file with an <code>analyze()</code> function
                                </small>
                            </div>

                            <div className="form-group">
                                <label className="form-label">Branch</label>
                                <input
                                    type="text"
                                    className="form-input"
                                    placeholder="main"
                                    value={githubBranch}
                                    onChange={(e) => setGithubBranch(e.target.value)}
                                />
                            </div>
                        </>
                    ) : (
                        <div className="form-group">
                            <label className="form-label">Webhook URL</label>
                            <input
                                type="text"
                                className="form-input"
                                placeholder="https://your-bot-api.com/analyze"
                                value={webhookUrl}
                                onChange={(e) => setWebhookUrl(e.target.value)}
                            />
                            <small style={{ color: 'var(--text-muted)', display: 'block', marginTop: '0.5rem' }}>
                                We will send a POST request with the news article to this URL.
                            </small>
                        </div>
                    )}

                    <div className="flex gap-1">
                        <button
                            className="btn btn-primary"
                            onClick={handleSaveBot}
                            disabled={saving}
                        >
                            {saving ? 'Saving...' : bot ? '💾 Update Bot' : '🚀 Register Bot'}
                        </button>

                        {bot && botMode === 'github' && (
                            <button
                                className="btn btn-secondary"
                                onClick={handlePullLatest}
                                disabled={pulling}
                            >
                                {pulling ? 'Pulling...' : '↻ Pull Latest Code'}
                            </button>
                        )}
                    </div>
                </div>

                {/* Code Preview Section */}
                {codeFiles.length > 0 && (
                    <div className="card mt-2">
                        <h3>📄 Your Bot Code</h3>
                        <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>
                            Preview of your cloned repository files.
                        </p>

                        {/* File Tabs */}
                        <div style={{
                            display: 'flex',
                            gap: '0.5rem',
                            marginBottom: '1rem',
                            borderBottom: '1px solid var(--border-color)',
                            paddingBottom: '0.5rem'
                        }}>
                            {codeFiles.map(file => (
                                <button
                                    key={file.name}
                                    onClick={() => setActiveFile(file.name)}
                                    style={{
                                        padding: '0.5rem 1rem',
                                        background: activeFile === file.name ? 'var(--primary-color)' : 'transparent',
                                        color: activeFile === file.name ? 'var(--bg-primary)' : 'var(--text-primary)',
                                        border: 'none',
                                        borderRadius: '4px',
                                        cursor: 'pointer',
                                        fontSize: '0.9rem',
                                        fontFamily: 'monospace'
                                    }}
                                >
                                    {file.name}
                                </button>
                            ))}
                        </div>

                        {/* Code Display */}
                        {codeFiles.map(file => (
                            activeFile === file.name && (
                                <div key={file.name}>
                                    <div style={{
                                        display: 'flex',
                                        justifyContent: 'space-between',
                                        alignItems: 'center',
                                        marginBottom: '0.5rem',
                                        color: 'var(--text-muted)',
                                        fontSize: '0.8rem'
                                    }}>
                                        <span>{file.name}</span>
                                        <span>{file.size} bytes {file.truncated && '(truncated)'}</span>
                                    </div>
                                    <pre style={{
                                        background: '#0d0505',
                                        padding: '1.5rem',
                                        borderRadius: '8px',
                                        overflow: 'auto',
                                        maxHeight: '400px',
                                        fontSize: '0.85rem',
                                        lineHeight: '1.5',
                                        border: '1px solid var(--border-color)'
                                    }}>
                                        <code>{file.content}</code>
                                    </pre>
                                </div>
                            )
                        ))}
                    </div>
                )}

                {/* Bot Requirements */}
                <div className="card mt-2">
                    <h3>📋 Bot Requirements</h3>
                    <p>Your GitHub repository must have this structure:</p>
                    <pre style={{
                        background: '#1a0a0a',
                        padding: '1.5rem',
                        borderRadius: '8px',
                        overflow: 'auto',
                        marginTop: '1rem'
                    }}>
                        {`your-bot-repo/
├── bot.py              # Required: Main bot file
├── requirements.txt    # Optional: Dependencies
└── README.md           # Optional: Documentation`}
                    </pre>

                    <h4 style={{ marginTop: '1.5rem' }}>Required: bot.py</h4>
                    <pre style={{
                        background: '#1a0a0a',
                        padding: '1.5rem',
                        borderRadius: '8px',
                        overflow: 'auto',
                        marginTop: '0.5rem'
                    }}>
                        {`def analyze(article_title, article_content):
    """
    Analyze a news article for fake news detection.
    
    Args:
        article_title (str): The headline
        article_content (str): The full article text
    
    Returns:
        dict: Must contain 'is_fake' (bool)
              Optional: 'confidence' (float 0-1)
    """
    # Your AI/ML logic here!
    # You can use any libraries: sklearn, transformers, etc.
    
    return {
        "is_fake": True,     # True = fake news
        "confidence": 0.85   # Your confidence level
    }`}
                    </pre>
                </div>

                {/* Tips */}
                <div className="card mt-2">
                    <h3>💡 Pro Tips</h3>
                    <ul style={{ paddingLeft: '1.5rem', color: 'var(--text-secondary)' }}>
                        <li>Use <code>requirements.txt</code> to specify your dependencies (numpy, scikit-learn, transformers, etc.)</li>
                        <li>You can use ML models, LLMs, rule-based systems, or any Python code</li>
                        <li>Faster responses get bonus points - optimize your code!</li>
                        <li>Push changes to GitHub and click "Pull Latest Code" to update</li>
                        <li>Make sure your repo is <strong>public</strong> or add our deploy key</li>
                    </ul>
                </div>
            </div>
        </div>
    )
}

export default DashboardPage
