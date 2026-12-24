import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppLayout } from "./layouts/AppLayout";
import { DiagnosePage } from "./pages/DiagnosePage";
import { ModelPage } from "./pages/ModelPage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<AppLayout />}>
          <Route index element={<DiagnosePage />} />
          <Route path="model" element={<ModelPage />} />
          <Route path="*" element={<DiagnosePage />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
