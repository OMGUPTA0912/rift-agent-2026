import { useState, useEffect } from 'react';

function App() {
  const [formData, setFormData] = useState({
    github_url: '',
    team_name: '',
    team_leader: ''
  });
  const [loading, setLoading] = useState(false);
  const [runId, setRunId] = useState(null);
  const [runStatus, setRunStatus] = useState(null);

  useEffect(() => {
    let interval;
    if (runId && (!runStatus || runStatus.status !== 'PASSED')) {
      interval = setInterval(async () => {
        try {
          const res = await fetch(`http://localhost:8000/api/status/${runId}`);
          const data = await res.json();
          setRunStatus(data);
          if (data.status === 'PASSED') {
            setLoading(false);
          }
        } catch (e) {
          console.error(e);
        }
      }, 1000);
    }
    return () => clearInterval(interval);
  }, [runId, runStatus]);

  const handleChange = (e) => {
    setFormData({...formData, [e.target.name]: e.target.value});
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setRunStatus(null);
    try {
      const res = await fetch('http://localhost:8000/api/run-agent', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(formData)
      });
      const data = await res.json();
      setRunId(data.run_id);
    } catch (e) {
      console.error(e);
      setLoading(false);
    }
  };

  const formatTime = (isoString) => {
    if (!isoString) return '';
    return new Date(isoString).toLocaleTimeString();
  };

  return (
    <div className="app-container">
      <header>
        <h1>RIFT AI DevOps Agent</h1>
        <p>Autonomous CI/CD Healing System</p>
      </header>

      <div className="grid-2">
        <div className="glass-panel">
          <h2>Input Configuration</h2>
          <form onSubmit={handleSubmit}>
            <div className="input-group">
              <label>GitHub Repository URL</label>
              <input 
                type="url" 
                name="github_url" 
                value={formData.github_url} 
                onChange={handleChange}
                placeholder="https://github.com/user/repo"
                required
              />
            </div>
            <div className="input-group">
              <label>Team Name</label>
              <input 
                type="text" 
                name="team_name" 
                value={formData.team_name} 
                onChange={handleChange}
                placeholder="e.g. RIFT ORGANISERS"
                required
              />
            </div>
            <div className="input-group">
              <label>Team Leader Name</label>
              <input 
                type="text" 
                name="team_leader" 
                value={formData.team_leader} 
                onChange={handleChange}
                placeholder="e.g. Saiyam Kumar"
                required
              />
            </div>
            <button type="submit" className="btn" disabled={loading}>
              {loading ? <><span className="spinner"></span> Analyzing Repository...</> : "Run Agent"}
            </button>
          </form>
        </div>

        {runStatus && (
          <div className="glass-panel">
            <h2>Run Summary</h2>
            <div style={{ marginBottom: '1rem' }}>
              <p><strong>Repo:</strong> <a href={runStatus.github_url} target="_blank" rel="noreferrer" style={{color: 'var(--primary)'}}>{runStatus.github_url}</a></p>
              <p><strong>Team:</strong> {runStatus.team_name} (Lead: {runStatus.team_leader})</p>
              <p><strong>Branch Created:</strong> {runStatus.branch_name}</p>
            </div>
            <div className="grid-2" style={{ gap: '1rem', marginBottom: '1rem' }}>
              <div style={{ background: 'rgba(0,0,0,0.2)', padding: '1rem', borderRadius: '8px', textAlign: 'center' }}>
                <div style={{fontSize: '2rem', color: 'var(--error)'}}>{runStatus.fixes ? runStatus.fixes.length : 0}</div>
                <div style={{fontSize: '0.8rem', color: 'var(--text-muted)'}}>Failures Detected</div>
              </div>
              <div style={{ background: 'rgba(0,0,0,0.2)', padding: '1rem', borderRadius: '8px', textAlign: 'center' }}>
                 <div style={{fontSize: '2rem', color: 'var(--success)'}}>{runStatus.fixes_applied || 0}</div>
                 <div style={{fontSize: '0.8rem', color: 'var(--text-muted)'}}>Fixes Applied</div>
              </div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <strong>Final CI/CD Status:</strong>
                <span className={`status-badge ${runStatus.status.toLowerCase()}`} style={{marginLeft: '1rem'}}>
                  {runStatus.status}
                </span>
              </div>
              {runStatus.end_time && (
                <div style={{color: 'var(--text-muted)', fontSize: '0.9rem'}}>
                  Time taken: {((new Date(runStatus.end_time) - new Date(runStatus.start_time))/1000).toFixed(1)}s
                </div>
              )}
            </div>
          </div>
        )}
      </div>

      {runStatus && (
        <>
          <div className="grid-2">
            <div className="glass-panel">
              <h2>Score Breakdown</h2>
              {runStatus.status === 'PASSED' ? (
                <>
                  <div className="score-number">{runStatus.score} / 100</div>
                  <div className="progress-bar-container">
                    <div className="progress-bar" style={{width: `${Math.min(100, Math.max(0, runStatus.score))}%`}}></div>
                  </div>
                  <div className="score-details">
                    <span>Base Score: 100</span>
                    <span className="text-success">+10 Speed Bonus</span>
                    <span className={((runStatus.commits - 20) * 2) > 0 ? "text-error" : ""}>
                       -{Math.max(0, (runStatus.commits - 20) * 2)} Efficiency Penalty
                    </span>
                  </div>
                </>
              ) : (
                <div style={{textAlign: 'center', padding: '2rem', color: 'var(--text-muted)'}}>
                  Waiting for completion to calculate score...
                </div>
              )}
            </div>

            <div className="glass-panel">
              <h2>CI/CD Status Timeline</h2>
              <div className="timeline">
                {runStatus.timeline?.map((item, i) => (
                  <div className="timeline-item" key={i}>
                    <div className="timeline-time">{formatTime(item.timestamp)} (Iteration: {item.iteration}/5)</div>
                    <div className="timeline-content">
                      {item.status}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <div className="glass-panel">
            <h2>Fixes Applied</h2>
            {runStatus.fixes && runStatus.fixes.length > 0 ? (
              <div style={{overflowX: 'auto'}}>
                <table>
                  <thead>
                    <tr>
                      <th>File</th>
                      <th>Bug Type</th>
                      <th>Line</th>
                      <th>Commit Message</th>
                      <th>Status</th>
                    </tr>
                  </thead>
                  <tbody>
                    {runStatus.fixes.map((fix, i) => (
                      <tr key={i}>
                        <td>{fix.file}</td>
                        <td>{fix.bug_type}</td>
                        <td>{fix.line_number}</td>
                        <td><code>{fix.commit_message}</code></td>
                        <td className={fix.status === 'Fixed' ? 'text-success' : 'text-error'}>
                          {fix.status === 'Fixed' ? '✓ Fixed' : '✗ Failed'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
             <p style={{color: 'var(--text-muted)'}}>No fixes applied yet...</p>
            )}
          </div>
        </>
      )}
    </div>
  );
}

export default App;
