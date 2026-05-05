import React, { useEffect } from "react";
import { useDispatch, useSelector } from "react-redux";
import InteractionForm from "./components/InteractionForm";
import AIChatPanel from "./components/AIChatPanel";
import { updateFormData } from "./store/interactionSlice";

function pad2(n) {
  return String(n).padStart(2, "0");
}

function nowDateTime() {
  const now = new Date();
  return {
    date: `${now.getFullYear()}-${pad2(now.getMonth() + 1)}-${pad2(now.getDate())}`,
    time: `${pad2(now.getHours())}:${pad2(now.getMinutes())}`
  };
}

export default function App() {
  const dispatch = useDispatch();
  const { formData } = useSelector((s) => s.interaction);

  const applyDefaultDateTime = () => {
    const patch = {};
    const { date, time } = nowDateTime();
    if (!formData.date) patch.date = date;
    if (!formData.time) patch.time = time;
    if (Object.keys(patch).length) dispatch(updateFormData(patch));
  };

  useEffect(() => {
    applyDefaultDateTime();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div className="app">
      <div className="pageTitle">Log HCP Interaction</div>
      <div className="layout">
        <InteractionForm />
        <AIChatPanel />
      </div>
    </div>
  );
}
