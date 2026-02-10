import { useState, useEffect } from 'react'
import axios from 'axios'

const API_URL = 'http://localhost:8000/api'

function AdminPage() {
    const [competitions, setCompetitions] = useState([])
    const [selectedCompetition, setSelectedCompetition] = useState(null)
    const [rounds, setRounds] = useState([])
    const [teams, setTeams] = useState([])
    const [bots, setBots] = useState([])
    const [loading, setLoading] = useState(true)
    const [message, setMessage] = useState({ type: '', text: '' })

    const [viewingRoundId, setViewingRoundId] = useState(null)
    const [roundResults, setRoundResults] = useState(null)

    // Form states
    const [newCompName, setNewCompName] = useState('')
    const [newArticle, setNewArticle] = useState({
        title: '',
        content: '',
        source: '',
        is_fake: false
    })

    useEffect(() => {
        fetchData()
    }, [])

    const fetchData = async () => {
        try {
            const [compRes, teamsRes, botsRes] = await Promise.all([
                axios.get(`${API_URL}/competitions/`),
                axios.get(`${API_URL}/teams/`),
                axios.get(`${API_URL}/bots/`)
            ])
            setCompetitions(compRes.data)
            setTeams(teamsRes.data)
            setBots(botsRes.data)

            if (compRes.data.length > 0) {
                selectCompetition(compRes.data[0])
            }
        } catch (err) {
            console.error('Failed to fetch data:', err)
        } finally {
            setLoading(false)
        }
    }

    const selectCompetition = async (comp) => {
        setSelectedCompetition(comp)
        try {
            const roundsRes = await axios.get(`${API_URL}/competitions/${comp.id}/rounds`)
            setRounds(roundsRes.data)
        } catch (err) {
            console.error('Failed to fetch rounds:', err)
        }
    }

    const createCompetition = async () => {
        if (!newCompName.trim()) return

        try {
            const response = await axios.post(`${API_URL}/competitions/`, {
                name: newCompName,
                description: 'Fake News Detection Competition'
            })
            setCompetitions([...competitions, response.data])
            setNewCompName('')
            setMessage({ type: 'success', text: 'Competition created!' })
        } catch (err) {
            setMessage({ type: 'error', text: 'Failed to create competition' })
        }
    }

    const createRound = async () => {
        if (!selectedCompetition) return

        const roundNumber = rounds.length + 1
        try {
            const response = await axios.post(`${API_URL}/competitions/${selectedCompetition.id}/rounds`, {
                round_number: roundNumber,
                name: `Round ${roundNumber}`,
                time_limit_seconds: 30
            })
            setRounds([...rounds, response.data])
            setMessage({ type: 'success', text: `Round ${roundNumber} created!` })
        } catch (err) {
            setMessage({ type: 'error', text: 'Failed to create round' })
        }
    }

    const addQuestion = async (roundId) => {
        if (!newArticle.content) {
            setMessage({ type: 'error', text: 'Please paste the article content' })
            return
        }

        try {
            // Auto-generate title if using old state, but effectively we just send empty title/source
            await axios.post(`${API_URL}/questions/${roundId}`, {
                article_title: newArticle.title || '', // Backend will auto-generate if empty
                article_content: newArticle.content,
                article_source: newArticle.source || '',
                is_fake: newArticle.is_fake,
                time_limit_seconds: 30
            })
            setNewArticle({ title: '', content: '', source: '', is_fake: false })
            setMessage({ type: 'success', text: 'Question added!' })
        } catch (err) {
            setMessage({ type: 'error', text: 'Failed to add question' })
        }
    }

    const startRound = async (roundId) => {
        try {
            const response = await axios.post(`${API_URL}/competitions/rounds/${roundId}/start`)
            setMessage({
                type: 'success',
                text: `Round started! ${response.data.questions_count} questions sent to ${response.data.bots_count} bots`
            })

            // Refresh rounds
            if (selectedCompetition) {
                const roundsRes = await axios.get(`${API_URL}/competitions/${selectedCompetition.id}/rounds`)
                setRounds(roundsRes.data)
            }
        } catch (err) {
            setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to start round' })
        }
    }

    const stopRound = async (roundId) => {
        try {
            await axios.post(`${API_URL}/competitions/rounds/${roundId}/end`)
            setMessage({ type: 'success', text: 'Round stopped!' })

            // Refresh rounds
            if (selectedCompetition) {
                const roundsRes = await axios.get(`${API_URL}/competitions/${selectedCompetition.id}/rounds`)
                setRounds(roundsRes.data)
            }
        } catch (err) {
            setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to stop round' })
        }
    }

    const deleteRound = async (roundId) => {
        if (!confirm('Are you sure? This will delete the round and all its questions/results.')) return

        try {
            await axios.delete(`${API_URL}/competitions/rounds/${roundId}`)
            setMessage({ type: 'success', text: 'Round deleted!' })

            // Refresh rounds
            if (selectedCompetition) {
                const roundsRes = await axios.get(`${API_URL}/competitions/${selectedCompetition.id}/rounds`)
                setRounds(roundsRes.data)
                if (viewingRoundId === roundId) setViewingRoundId(null)
            }
        } catch (err) {
            setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to delete round' })
        }
    }

    const deleteBot = async (botId) => {
        if (!confirm('Are you sure you want to delete this bot?')) return

        try {
            await axios.delete(`${API_URL}/bots/${botId}`)
            // Refresh bots list
            const botsRes = await axios.get(`${API_URL}/bots/`)
            setBots(botsRes.data)
            setMessage({ type: 'success', text: 'Bot deleted!' })
        } catch (err) {
            setMessage({ type: 'error', text: err.response?.data?.detail || 'Failed to delete bot' })
        }
    }

    const viewResults = async (roundId) => {
        if (viewingRoundId === roundId) {
            setViewingRoundId(null)
            return
        }

        try {
            const response = await axios.get(`${API_URL}/competitions/rounds/${roundId}/results`)
            setRoundResults(response.data)
            setViewingRoundId(roundId)
        } catch (err) {
            console.error(err)
            setMessage({ type: 'error', text: 'Failed to fetch round results' })
        }
    }

    if (loading) {
        return (
            <div className="page flex-center">
                <div className="animate-pulse text-primary">Loading admin panel...</div>
            </div>
        )
    }

    return (
        <div className="page">
            <div className="container">
                <h2>🛠️ Admin Panel</h2>
                <p>Manage competitions, rounds, and questions</p>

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

                <div className="grid grid-2 mt-2">
                    {/* Left Column */}
                    <div>
                        {/* Stats */}
                        <div className="card mb-2">
                            <h3>📊 Overview</h3>
                            <div className="grid grid-3" style={{ gap: '1rem', marginTop: '1rem' }}>
                                <div className="text-center">
                                    <p className="text-primary" style={{ fontSize: '2rem', fontWeight: 'bold' }}>{teams.length}</p>
                                    <p>Teams</p>
                                </div>
                                <div className="text-center">
                                    <p className="text-primary" style={{ fontSize: '2rem', fontWeight: 'bold' }}>{bots.length}</p>
                                    <p>Bots</p>
                                </div>
                                <div className="text-center">
                                    <p className="text-primary" style={{ fontSize: '2rem', fontWeight: 'bold' }}>{competitions.length}</p>
                                    <p>Competitions</p>
                                </div>
                            </div>

                            {/* Bot List */}
                            {bots.length > 0 && (
                                <div style={{ marginTop: '1.5rem', borderTop: '1px solid var(--border-color)', paddingTop: '1rem' }}>
                                    <h4>🤖 Registered Bots</h4>
                                    <ul style={{ listStyle: 'none', marginTop: '0.5rem' }}>
                                        {bots.map((bot) => {
                                            const team = teams.find(t => t.id === bot.team_id)
                                            return (
                                                <li key={bot.id} style={{
                                                    padding: '0.75rem',
                                                    borderRadius: '6px',
                                                    marginBottom: '0.5rem',
                                                    background: 'rgba(220, 38, 38, 0.05)',
                                                    border: '1px solid var(--border-color)',
                                                    display: 'flex',
                                                    justifyContent: 'space-between',
                                                    alignItems: 'center'
                                                }}>
                                                    <div>
                                                        <strong>{bot.name}</strong>
                                                        <span style={{ color: 'var(--text-muted)', marginLeft: '0.5rem', fontSize: '0.85rem' }}>
                                                            by {team?.team_name || `Team ${bot.team_id}`}
                                                        </span>
                                                        <br />
                                                        <small style={{ color: 'var(--text-secondary)' }}>
                                                            {bot.github_url ? (
                                                                <a href={bot.github_url} target="_blank" rel="noopener noreferrer" style={{ color: 'var(--primary-color)' }}>
                                                                    {bot.github_url.replace('https://github.com/', '')}
                                                                </a>
                                                            ) : 'No GitHub URL'}
                                                        </small>
                                                    </div>
                                                    <div className="flex gap-1">
                                                        <span className={`status-badge ${bot.is_active ? 'active' : 'pending'}`}>
                                                            {bot.is_active ? 'Active' : 'Inactive'}
                                                        </span>
                                                        <button
                                                            className="btn"
                                                            onClick={() => deleteBot(bot.id)}
                                                            style={{
                                                                padding: '0.25rem 0.5rem',
                                                                background: 'transparent',
                                                                border: '1px solid #ef4444',
                                                                color: '#ef4444',
                                                                fontSize: '0.8rem'
                                                            }}
                                                        >
                                                            🗑️ Delete
                                                        </button>
                                                    </div>
                                                </li>
                                            )
                                        })}
                                    </ul>
                                </div>
                            )}
                        </div>

                        {/* Create Competition */}
                        <div className="card mb-2">
                            <h3>➕ Create Competition</h3>
                            <div className="flex gap-1" style={{ marginTop: '1rem' }}>
                                <input
                                    type="text"
                                    className="form-input"
                                    placeholder="Competition name"
                                    value={newCompName}
                                    onChange={(e) => setNewCompName(e.target.value)}
                                />
                                <button className="btn btn-primary" onClick={createCompetition}>
                                    Create
                                </button>
                            </div>
                        </div>

                        {/* Competitions List */}
                        <div className="card">
                            <h3>📋 Competitions</h3>
                            {competitions.length === 0 ? (
                                <p>No competitions yet</p>
                            ) : (
                                <ul style={{ listStyle: 'none', marginTop: '1rem' }}>
                                    {competitions.map((comp) => (
                                        <li
                                            key={comp.id}
                                            onClick={() => selectCompetition(comp)}
                                            style={{
                                                padding: '1rem',
                                                cursor: 'pointer',
                                                borderRadius: '8px',
                                                marginBottom: '0.5rem',
                                                background: selectedCompetition?.id === comp.id ? 'rgba(220, 38, 38, 0.1)' : 'transparent',
                                                border: selectedCompetition?.id === comp.id ? '1px solid var(--primary)' : '1px solid var(--border-color)'
                                            }}
                                        >
                                            <strong>{comp.name}</strong>
                                            <span className={`status-badge ${comp.status === 'active' ? 'active' : 'pending'}`} style={{ marginLeft: '1rem' }}>
                                                {comp.status}
                                            </span>
                                        </li>
                                    ))}
                                </ul>
                            )}
                        </div>
                    </div>

                    {/* Right Column - Selected Competition */}
                    <div>
                        {selectedCompetition ? (
                            <>
                                {/* Rounds */}
                                <div className="card mb-2">
                                    <div className="flex" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
                                        <h3>🔄 Rounds for "{selectedCompetition.name}"</h3>
                                        <button className="btn btn-secondary" onClick={createRound} style={{ padding: '0.5rem 1rem' }}>
                                            + Add Round
                                        </button>
                                    </div>

                                    {rounds.length === 0 ? (
                                        <p style={{ marginTop: '1rem' }}>No rounds yet. Create one!</p>
                                    ) : (
                                        <ul style={{ listStyle: 'none', marginTop: '1rem' }}>
                                            {rounds.map((round) => (
                                                <li
                                                    key={round.id}
                                                    style={{
                                                        padding: '1rem',
                                                        borderRadius: '8px',
                                                        marginBottom: '0.5rem',
                                                        border: '1px solid var(--border-color)',
                                                        background: 'rgba(20, 20, 20, 0.5)'
                                                    }}
                                                >
                                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                                        <div>
                                                            <strong>{round.name || `Round ${round.round_number}`}</strong>
                                                            <span className={`status-badge ${round.status === 'active' ? 'active' : round.status === 'completed' ? 'active' : 'pending'}`} style={{ marginLeft: '1rem' }}>
                                                                {round.status}
                                                            </span>
                                                        </div>
                                                        <div className="flex gap-1">
                                                            <button
                                                                className={`btn ${round.status === 'active' ? 'btn-secondary' : 'btn-primary'}`}
                                                                onClick={() => round.status === 'active' ? stopRound(round.id) : startRound(round.id)}
                                                                disabled={round.status === 'completed'}
                                                                style={{ padding: '0.5rem 1rem' }}
                                                            >
                                                                {round.status === 'pending' ? '▶ Start' : round.status === 'active' ? '⏹ Stop' : '✓ Done'}
                                                            </button>
                                                            <button
                                                                className="btn btn-secondary"
                                                                onClick={() => viewResults(round.id)}
                                                                style={{ padding: '0.5rem 1rem' }}
                                                            >
                                                                {viewingRoundId === round.id ? 'Hide' : '📊 Results'}
                                                            </button>
                                                            <button
                                                                className="btn"
                                                                onClick={() => deleteRound(round.id)}
                                                                style={{
                                                                    padding: '0.5rem 1rem',
                                                                    background: 'transparent',
                                                                    border: '1px solid #ef4444',
                                                                    color: '#ef4444'
                                                                }}
                                                            >
                                                                🗑️
                                                            </button>
                                                        </div>
                                                    </div>

                                                    {viewingRoundId === round.id && roundResults && roundResults.round_id === round.id && (
                                                        <div style={{ marginTop: '1rem', borderTop: '1px solid var(--border-color)', paddingTop: '1rem' }}>
                                                            <h5>🏆 Round Results</h5>
                                                            {roundResults.results.length === 0 ? (
                                                                <p className="text-secondary">No responses recorded yet.</p>
                                                            ) : (
                                                                <div className="grid gap-1 mt-1">
                                                                    {roundResults.results.map((botResult, idx) => (
                                                                        <div key={botResult.bot_id} style={{
                                                                            background: 'rgba(0,0,0,0.3)',
                                                                            padding: '0.75rem',
                                                                            borderRadius: '6px',
                                                                            border: '1px solid var(--border-color)'
                                                                        }}>
                                                                            <div className="flex" style={{ justifyContent: 'space-between', marginBottom: '0.5rem' }}>
                                                                                <strong>#{idx + 1} {botResult.bot_name} <span className="text-secondary">({botResult.team_name})</span></strong>
                                                                                <span style={{ color: 'var(--primary-color)', fontWeight: 'bold' }}>{botResult.total_score.toFixed(1)} pts</span>
                                                                            </div>

                                                                            <div style={{ fontSize: '0.85rem' }}>
                                                                                {botResult.responses.map((resp, i) => (
                                                                                    <div key={i} style={{
                                                                                        display: 'flex',
                                                                                        justifyContent: 'space-between',
                                                                                        padding: '0.25rem 0',
                                                                                        borderBottom: '1px solid rgba(255,255,255,0.05)'
                                                                                    }}>
                                                                                        <span style={{ maxWidth: '60%', overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                                                                                            Q{i + 1}: {resp.article_title}
                                                                                        </span>
                                                                                        <span>
                                                                                            {resp.error_message ? (
                                                                                                <span style={{ color: '#ef4444' }}>⚠️ Error</span>
                                                                                            ) : (
                                                                                                <>
                                                                                                    <span style={{ color: resp.is_correct ? '#22c55e' : '#ef4444', marginRight: '0.5rem' }}>
                                                                                                        {resp.is_correct ? '✓ Correct' : '✗ Wrong'}
                                                                                                    </span>
                                                                                                    <span className="text-secondary">
                                                                                                        ({resp.bot_answer ? 'Fake' : 'Real'}) {resp.response_time_ms}ms
                                                                                                    </span>
                                                                                                </>
                                                                                            )}
                                                                                        </span>
                                                                                    </div>
                                                                                ))}
                                                                            </div>
                                                                        </div>
                                                                    ))}
                                                                </div>
                                                            )}
                                                        </div>
                                                    )}
                                                </li>
                                            ))}
                                        </ul>
                                    )}
                                </div>

                                {/* Add Question */}
                                {rounds.length > 0 && (
                                    <div className="card">
                                        <h3>📰 Add Question to Round {rounds[rounds.length - 1].round_number}</h3>

                                        <div className="form-group">
                                            <label className="form-label">Article Content</label>
                                            <textarea
                                                className="form-input"
                                                placeholder="Paste the full article text here..."
                                                value={newArticle.content}
                                                onChange={(e) => setNewArticle({ ...newArticle, content: e.target.value })}
                                                rows={8}
                                                style={{ resize: 'vertical' }}
                                            />
                                        </div>

                                        <div className="form-group">
                                            <label className="form-label flex gap-1" style={{ alignItems: 'center' }}>
                                                <input
                                                    type="checkbox"
                                                    checked={newArticle.is_fake}
                                                    onChange={(e) => setNewArticle({ ...newArticle, is_fake: e.target.checked })}
                                                />
                                                This is FAKE news (ground truth)
                                            </label>
                                        </div>

                                        <button
                                            className="btn btn-primary"
                                            onClick={() => addQuestion(rounds[rounds.length - 1].id)}
                                        >
                                            ➕ Add Question
                                        </button>
                                    </div>
                                )}
                            </>
                        ) : (
                            <div className="card text-center">
                                <p>Select a competition to manage rounds</p>
                            </div>
                        )}
                    </div>
                </div>
            </div>
        </div>
    )
}

export default AdminPage
