import { Navigate, Route, Routes } from "react-router";

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<div className="p-6">登录页</div>} />
      <Route path="/" element={<div className="p-6">聊天页</div>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
