import React, { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";

import AssistantPanel from "./components/AssistantPanel.jsx";
import AiDrivenForm from "./components/AiDrivenForm.jsx";
import { fetchHcps, fetchInteractions } from "./store/crmSlice.js";

export default function App() {
  const dispatch = useDispatch();
  const { selectedHcpId, status, error } = useSelector((state) => state.crm);

  useEffect(() => {
    dispatch(fetchHcps());
  }, [dispatch]);

  useEffect(() => {
    if (selectedHcpId) dispatch(fetchInteractions(selectedHcpId));
  }, [dispatch, selectedHcpId]);

  return (
    <main className="app-shell">
      {error && <div className="error-banner">{error}</div>}
      {status === "loading" && <div className="loading-bar" />}

      <section className="log-layout">
        <AiDrivenForm />
        <AssistantPanel />
      </section>
    </main>
  );
}
