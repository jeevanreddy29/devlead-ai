import { BrowserRouter, Route, Routes } from "react-router-dom";
import { PublicWebsite } from "./pages/PublicWebsite";
import { CrmLayout } from "./pages/CrmLayout";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<PublicWebsite />} />
        <Route path="/crm" element={<CrmLayout />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;
