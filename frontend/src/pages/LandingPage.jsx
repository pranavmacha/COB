import { Link } from 'react-router-dom'

function LandingPage() {
    return (
        <div className="page">
            {/* Hero Section */}
            <section className="hero">
                <div className="container">
                    <h1>BOT ARENA</h1>
                    <p className="hero-subtitle">
                        The ultimate AI competition. Build your fake news detection bot and compete against 100+ participants.
                        May the best algorithm win.
                    </p>
                    <div className="flex-center gap-2">
                        <Link to="/register" className="btn btn-primary">
                            🚀 Register Your Team
                        </Link>
                        <Link to="/leaderboard" className="btn btn-secondary">
                            📊 View Leaderboard
                        </Link>
                    </div>
                </div>
            </section>

            {/* How It Works */}
            <section className="container mt-3">
                <h2 className="text-center mb-2">How It Works</h2>
                <div className="grid grid-3">
                    <div className="card">
                        <div className="text-primary" style={{ fontSize: '3rem', marginBottom: '1rem' }}>📝</div>
                        <h3>1. Register</h3>
                        <p>Create your team and get access to the bot development portal.</p>
                    </div>
                    <div className="card">
                        <div className="text-primary" style={{ fontSize: '3rem', marginBottom: '1rem' }}>💻</div>
                        <h3>2. Build Your Bot</h3>
                        <p>Write Python code that analyzes news articles and determines if they're real or fake.</p>
                    </div>
                    <div className="card">
                        <div className="text-primary" style={{ fontSize: '3rem', marginBottom: '1rem' }}>🏆</div>
                        <h3>3. Compete</h3>
                        <p>Your bot competes in rounds against others. Accuracy + speed = victory!</p>
                    </div>
                </div>
            </section>

            {/* Competition Details */}
            <section className="container mt-3">
                <h2 className="text-center mb-2">Competition Format</h2>
                <div className="grid grid-2">
                    <div className="card">
                        <h3>🎯 Scoring System</h3>
                        <p><strong>Correct Answer:</strong> 100 points</p>
                        <p><strong>Speed Bonus:</strong> Up to 50 points (faster = more points)</p>
                        <p className="text-primary">Formula: Score = 100 × Correct + max(0, 50 - response_time_ms/100)</p>
                    </div>
                    <div className="card">
                        <h3>⚡ Round Structure</h3>
                        <p><strong>Each round:</strong> Multiple news articles are sent to all bots</p>
                        <p><strong>Time limit:</strong> 30 seconds per article</p>
                        <p><strong>Elimination:</strong> Bottom 50% eliminated each round</p>
                    </div>
                </div>
            </section>

            {/* Bot Requirements */}
            <section className="container mt-3 mb-3">
                <h2 className="text-center mb-2">Bot Requirements</h2>
                <div className="card">
                    <p>Your bot must implement an <code>analyze</code> function that takes the article title and content:</p>
                    <pre style={{
                        background: '#1a0a0a',
                        padding: '1.5rem',
                        borderRadius: '8px',
                        overflow: 'auto',
                        marginTop: '1rem'
                    }}>
                        {`def analyze(article_title, article_content):
    """
    Analyze a news article and determine if it's fake or real.
    
    Args:
        article_title (str): The title of the article
        article_content (str): The full content
    
    Returns:
        dict: Must contain 'is_fake' (bool)
              Optionally 'confidence' (float 0-1)
    """
    # Your AI logic here!
    
    return {
        "is_fake": True,     # True = fake news, False = real news
        "confidence": 0.85   # Optional: how confident is your bot?
    }`}
                    </pre>
                </div>
            </section>
        </div>
    )
}

export default LandingPage
