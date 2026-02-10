import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'

const API_URL = 'http://localhost:8000/api'

function RegisterPage() {
    const navigate = useNavigate()
    const [formData, setFormData] = useState({
        name: '',
        email: ''
    })
    const [loading, setLoading] = useState(false)
    const [error, setError] = useState('')
    const [success, setSuccess] = useState(false)
    const [teamId, setTeamId] = useState(null)

    const handleChange = (e) => {
        setFormData({
            ...formData,
            [e.target.name]: e.target.value
        })
        setError('')
    }

    const handleSubmit = async (e) => {
        e.preventDefault()
        setLoading(true)
        setError('')

        try {
            const response = await axios.post(`${API_URL}/teams/`, formData)
            setTeamId(response.data.id)
            setSuccess(true)

            // Store team ID in localStorage for dashboard
            localStorage.setItem('teamId', response.data.id)
            localStorage.setItem('teamName', response.data.name)

        } catch (err) {
            if (err.response?.data?.detail) {
                setError(err.response.data.detail)
            } else {
                setError('Failed to register. Please try again.')
            }
        } finally {
            setLoading(false)
        }
    }

    if (success) {
        return (
            <div className="page">
                <div className="container" style={{ maxWidth: '500px' }}>
                    <div className="card text-center">
                        <div style={{ fontSize: '4rem', marginBottom: '1rem' }}>🎉</div>
                        <h2>Registration Successful!</h2>
                        <p>Welcome to Bot Arena! Your team ID is: <strong className="text-primary">{teamId}</strong></p>
                        <p>Next step: Create your bot in the dashboard.</p>
                        <button
                            className="btn btn-primary mt-2"
                            onClick={() => navigate('/dashboard')}
                        >
                            Go to Dashboard →
                        </button>
                    </div>
                </div>
            </div>
        )
    }

    return (
        <div className="page">
            <div className="container" style={{ maxWidth: '500px' }}>
                <div className="card">
                    <h2 className="text-center">Register Your Team</h2>
                    <p className="text-center">Join the competition and build your AI bot!</p>

                    {error && (
                        <div className="status-badge error" style={{
                            width: '100%',
                            justifyContent: 'center',
                            padding: '1rem',
                            marginBottom: '1rem'
                        }}>
                            ⚠️ {error}
                        </div>
                    )}

                    <form onSubmit={handleSubmit}>
                        <div className="form-group">
                            <label className="form-label">Team Name</label>
                            <input
                                type="text"
                                name="name"
                                className="form-input"
                                placeholder="Enter your team name"
                                value={formData.name}
                                onChange={handleChange}
                                required
                                minLength={2}
                                maxLength={100}
                            />
                        </div>

                        <div className="form-group">
                            <label className="form-label">Email Address</label>
                            <input
                                type="email"
                                name="email"
                                className="form-input"
                                placeholder="team@example.com"
                                value={formData.email}
                                onChange={handleChange}
                                required
                            />
                        </div>

                        <button
                            type="submit"
                            className="btn btn-primary"
                            style={{ width: '100%' }}
                            disabled={loading}
                        >
                            {loading ? 'Registering...' : '🚀 Register Team'}
                        </button>
                    </form>
                </div>
            </div>
        </div>
    )
}

export default RegisterPage
