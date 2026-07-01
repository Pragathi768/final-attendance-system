import { useState } from "react";
import "./App.css";

const BASE_URL = "http://172.17.6.206:5000";

function App() {
  const [portal, setPortal] = useState("home");
  const [view, setView] = useState("dashboard");
  const [selectedSubject, setSelectedSubject] = useState(null);

  // Lecturer states
  const [file, setFile] = useState(null);
  const [subject, setSubject] = useState("");
  const [lecturerId, setLecturerId] = useState("");
  const [lecturerName, setLecturerName] = useState("");
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);

  // Student states
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [student, setStudent] = useState(null);
  const [dashboard, setDashboard] = useState(null);

  // -------------------------------
  // FETCH LECTURER
  // -------------------------------
  const fetchLecturer = async () => {
    try {
      const res = await fetch(`${BASE_URL}/lecturer/${lecturerId}`);
      const data = await res.json();

      if (data.name) setLecturerName(data.name);
      else alert("Lecturer not found");
    } catch {
      alert("Backend error");
    }
  };

  // -------------------------------
  // FILE CHANGE
  // -------------------------------
  const handleFileChange = (e) => {
    setFile(e.target.files[0]);
  };

  // -------------------------------
  // TAKE ATTENDANCE
  // -------------------------------
  const handleSubmit = async () => {
    if (!file || !subject || !lecturerId) {
      alert("Fill all fields");
      return;
    }

    const formData = new FormData();
    formData.append("image", file);
    formData.append("subject", subject);
    formData.append("lecturer_id", lecturerId);

    try {
      setLoading(true);

      const res = await fetch(`${BASE_URL}/attendance`, {
        method: "POST",
        body: formData,
      });

      const data = await res.json();
      setResult(data);
    } catch {
      alert("Attendance failed");
    } finally {
      setLoading(false);
    }
  };

  // -------------------------------
  // MOVE STUDENTS
  // -------------------------------
  const moveToAbsent = (student) => {
    setResult({
      ...result,
      present: result.present.filter((s) => s.id !== student.id),
      absent: [...result.absent, student],
    });
  };

  const moveToPresent = (student) => {
    setResult({
      ...result,
      absent: result.absent.filter((s) => s.id !== student.id),
      present: [...result.present, student],
    });
  };

  // -------------------------------
  // SAVE ATTENDANCE
  // -------------------------------
  const saveAttendance = async () => {
    try {
      const res = await fetch(`${BASE_URL}/update-attendance`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
  subject,
  lecturer_id: lecturerId,
  session_id: result.session_id,   // 🔥 ADD THIS
  present: result.present,
  absent: result.absent,
})
      });

      const data = await res.json();
      alert(data.message);
    } catch {
      alert("Save failed");
    }
  };

  // -------------------------------
  // STUDENT LOGIN
  // -------------------------------
  const studentLogin = async () => {
    try {
      const res = await fetch(`${BASE_URL}/student-login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({ email, password }),
      });

      const data = await res.json();

      if (res.ok && data.id) {
        setStudent(data);
        loadDashboard(data.id);
      } else {
        alert(data.error || "Invalid credentials");
      }
    } catch {
      alert("Login failed");
    }
  };

  // -------------------------------
  // LOAD DASHBOARD
  // -------------------------------
  const loadDashboard = async (id) => {
    try {
      const res = await fetch(`${BASE_URL}/student-dashboard/${id}`);
      const data = await res.json();
      setDashboard(data);
    } catch {
      alert("Dashboard load failed");
    }
  };

  // -------------------------------
  // HOME
  // -------------------------------
  if (portal === "home") {
    return (
      <div className="container">
        <h1>📸 Smart Attendance System</h1>

        <div className="card">
          <button onClick={() => setPortal("lecturer")}>
            👨‍🏫 Lecturer Portal
          </button>

          <button onClick={() => setPortal("student")}>
            🎓 Student Portal
          </button>
        </div>
      </div>
    );
  }

  // -------------------------------
  // STUDENT PORTAL
  // -------------------------------
  if (portal === "student") {
    return (
      <div className="container">
        <h1>🎓 Student Portal</h1>

        {!student ? (
          <div className="card">
            <input
              type="text"
              placeholder="Email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
            />

            <input
              type="password"
              placeholder="Password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />

            <button onClick={studentLogin}>Login</button>
            <button onClick={() => setPortal("home")}>⬅ Back</button>
          </div>
        ) : (
          dashboard && (
            <>
              {/* DASHBOARD */}
              {view === "dashboard" && (
                <div
                  className="dashboard-card"
                  onClick={() => setView("subjects")}
                >
                  <h2>{dashboard.name}</h2>
                  <p>Roll: {dashboard.rollno}</p>

                  <div className="progress-circle">
                    {dashboard?.overall_percentage ?? 0}%
                  </div>

                  <p>
                    {dashboard?.present ?? 0} /{" "}
                    {dashboard?.total_classes ?? 0} Classes
                  </p>

                  <div className="progress-bar">
                    <div
                      className="progress-fill"
                      style={{
                        width: `${dashboard?.overall_percentage ?? 0}%`,
                      }}
                    ></div>
                  </div>

                  <p>👉 Click to view subjects</p>
                </div>
              )}

              {/* SUBJECTS */}
              {view === "subjects" && (
                <div className="subjects-container">
                  <h2>📘 Subjects</h2>

                  {dashboard?.subjects?.map((sub, i) => (
  <div
    key={i}
    className="subject-card"
    onClick={() => {
      setSelectedSubject(sub);
      setView("detail");
    }}
  >
    <h3>{sub.subject}</h3>

    <p><b>{sub.present}</b> / {sub.total_classes} Classes</p>
    <p>Absent: {sub.absent}</p>

    <p>{sub.percentage}%</p>

    <div className="progress-bar">
      <div
        className="progress-fill"
        style={{
          width: `${sub.percentage}%`,
        }}
      ></div>
    </div>
  </div>
))}

                    

                  <button onClick={() => setView("dashboard")}>
                    ⬅ Back
                  </button>
                </div>
              )}

              {/* SUBJECT DETAIL */}
              {view === "detail" && selectedSubject && (
                <div className="detail-card">
                  <h2>{selectedSubject.subject}</h2>

                  <h1>{selectedSubject?.percentage ?? 0}%</h1>

                  <p>Present: {selectedSubject?.present ?? 0}</p>
                  <p>Absent: {selectedSubject?.absent ?? 0}</p>
                  <p>Total: {selectedSubject?.total_classes ?? 0}</p>

                  <button onClick={() => setView("subjects")}>
                    ⬅ Back
                  </button>
                </div>
              )}

              {/* LOGOUT */}
              <button
                onClick={() => {
                  setStudent(null);
                  setDashboard(null);
                  setView("dashboard");
                }}
              >
                Logout
              </button>
            </>
          )
        )}
      </div>
    );
  }

  // -------------------------------
  // LECTURER PORTAL
  // -------------------------------
  return (
    <div className="container">
      <h1>👨‍🏫 Lecturer Portal</h1>

      <div className="card">
        <input
          type="number"
          placeholder="Lecturer ID"
          value={lecturerId}
          onChange={(e) => setLecturerId(e.target.value)}
        />

        <button onClick={fetchLecturer}>Load Lecturer</button>

        {lecturerName && <h3>👨‍🏫 {lecturerName}</h3>}

        <input
          type="text"
          placeholder="Subject"
          value={subject}
          onChange={(e) => setSubject(e.target.value)}
        />

        <input type="file" accept="image/*" onChange={handleFileChange} />

        <button onClick={handleSubmit}>
          {loading ? "Processing..." : "Take Attendance"}
        </button>

        <button onClick={() => setPortal("home")}>⬅ Back</button>
      </div>

      {result && (
        <div className="result-card">
          <h2>📊 Results</h2>

          <p>Subject: {result.subject}</p>
          <p>Total Present: {result.present.length}</p>
          <p>Total Absent: {result.absent.length}</p>

          <div className="lists">
            <div>
              <h3>🟢 Present</h3>
              {result.present.map((s) => (
                <div key={s.id}>
                  {s.id} - {s.name}
                  <button onClick={() => moveToAbsent(s)}>❌</button>
                </div>
              ))}
            </div>

            <div>
              <h3>🔴 Absent</h3>
              {result.absent.map((s) => (
                <div key={s.id}>
                  {s.id} - {s.name}
                  <button onClick={() => moveToPresent(s)}>✅</button>
                </div>
              ))}
            </div>
          </div>

          <button onClick={saveAttendance}>💾 Save Attendance</button>
        </div>
      )}
    </div>
  );
}

export default App;