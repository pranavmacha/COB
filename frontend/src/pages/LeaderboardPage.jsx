import { useState, useEffect, useRef } from 'react'
import axios from 'axios'

const API_URL = 'http://localhost:8000/api'
const WS_URL = 'ws://localhost:8000/api/leaderboard/ws'

function LeaderboardPage() {
    const [leaderboard, setLeaderboard] = useState([])
    const [loading, setLoading] = useState(true)
    const [connected, setConnected] = useState(false)
    const wsRef = useRef(null)

    // Fetch initial leaderboard
    useEffect(() => {
        fetchLeaderboard()
        connectWebSocket()

        return () => {
            if (wsRef.current) {
                wsRef.current.close()
            }
        }
    }, [])

    const fetchLeaderboard = async () => {
        try {
            const response = await axios.get(`${API_URL}/leaderboard/`)
            setLeaderboard(response.data.entries)
        } catch (err) {
            console.error('Failed to fetch leaderboard:', err)
        } finally {
            setLoading(false)
        }
    }

    const connectWebSocket = () => {
        try {
            wsRef.current = new WebSocket(WS_URL)

            wsRef.current.onopen = () => {
                console.log('WebSocket connected')
                setConnected(true)
            }

            wsRef.current.onmessage = (event) => {
                const data = JSON.parse(event.data)
                if (data.entries) {
                    setLeaderboard(data.entries)
                }
            }

            wsRef.current.onclose = () => {
                console.log('WebSocket disconnected')
                setConnected(false)
                // Attempt to reconnect after 3 seconds
                setTimeout(connectWebSocket, 3000)
            }

            wsRef.current.onerror = (error) => {
                console.error('WebSocket error:', error)
                setConnected(false)
            }
        } catch (err) {
            console.error('Failed to connect WebSocket:', err)
        }
    }

    const getRankClass = (rank) => {
        if (rank === 1) return 'first'
        if (rank === 2) return 'second'
        if (rank === 3) return 'third'
        return ''
    }

    const getRankEmoji = (rank) => {
        if (rank === 1) return '🥇'
        if (rank === 2) return '🥈'
        if (rank === 3) return '🥉'
        return rank
    }

    if (loading) {
        return (
            <div className="page flex-center">
                <div className="animate-pulse text-primary">Loading leaderboard...</div>
            </div>
        )
    }

    return (
        <div className="page">
            <div className="container">
                {/* Header */}
                <div className="flex" style={{ justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
                    <div>
                        <h2>🏆 Live Leaderboard</h2>
                        <p>Real-time rankings based on accuracy and speed</p>
                    </div>
                    <div className="flex gap-1" style={{ alignItems: 'center' }}>
                        <span className={`status-badge ${connected ? 'active' : 'error'}`}>
                            {connected ? '🔴 LIVE' : '○ Offline'}
                        </span>
                        <button
                            className="btn btn-secondary"
                            onClick={fetchLeaderboard}
                            style={{ padding: '0.5rem 1rem' }}
                        >
                            ↻ Refresh
                        </button>
                    </div>
                </div>

                {/* Leaderboard Table */}
                <div className="leaderboard">
                    <div className="leaderboard-header">
                        <span className="leaderboard-title">Competition Rankings</span>
                        <span>{leaderboard.length} Teams</span>
                    </div>

                    {leaderboard.length === 0 ? (
                        <div className="text-center" style={{ padding: '3rem' }}>
                            <div style={{ fontSize: '3rem', marginBottom: '1rem' }}>🤖</div>
                            <p>No scores yet. Waiting for competition to begin...</p>
                        </div>
                    ) : (
                        <table className="leaderboard-table">
                            <thead>
                                <tr>
                                    <th>Rank</th>
                                    <th>Team</th>
                                    <th>Bot</th>
                                    <th>Score</th>
                                    <th>Accuracy</th>
                                    <th>Avg Time</th>
                                </tr>
                            </thead>
                            <tbody>
                                {leaderboard.map((entry) => (
                                    <tr key={entry.team_id}>
                                        <td>
                                            <span className={`leaderboard-rank ${getRankClass(entry.rank)}`}>
                                                {getRankEmoji(entry.rank)}
                                            </span>
                                        </td>
                                        <td>{entry.team_name}</td>
                                        <td>{entry.bot_name}</td>
                                        <td className="leaderboard-score">
                                            {entry.total_score.toFixed(0)}
                                        </td>
                                        <td>
                                            {entry.total_answers > 0
                                                ? `${((entry.correct_answers / entry.total_answers) * 100).toFixed(1)}%`
                                                : '-'
                                            }
                                            <span style={{ color: 'var(--text-muted)', marginLeft: '0.5rem' }}>
                                                ({entry.correct_answers}/{entry.total_answers})
                                            </span>
                                        </td>
                                        <td>
                                            {entry.avg_response_time_ms > 0
                                                ? `${entry.avg_response_time_ms.toFixed(0)}ms`
                                                : '-'
                                            }
                                        </td>
                                    </tr>
                                ))}
                            </tbody>
                        </table>
                    )}
                </div>

                {/* Legend */}
                <div className="card mt-2">
                    <h3>📊 Scoring Breakdown</h3>
                    <div className="grid grid-3">
                        <div>
                            <p className="text-primary" style={{ fontSize: '2rem', fontWeight: 'bold' }}>100</p>
                            <p>Points per correct answer</p>
                        </div>
                        <div>
                            <p className="text-primary" style={{ fontSize: '2rem', fontWeight: 'bold' }}>+50</p>
                            <p>Max speed bonus</p>
                        </div>
                        <div>
                            <p className="text-primary" style={{ fontSize: '2rem', fontWeight: 'bold' }}>30s</p>
                            <p>Time limit per question</p>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    )
}

export default LeaderboardPage
