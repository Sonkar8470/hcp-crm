import { createSlice } from "@reduxjs/toolkit";

const initialState = {
  formData: {
    hcp_name: "",
    interaction_type: "Meeting",
    date: "",
    time: "",
    attendees: [],
    topics_discussed: "",
    materials_shared: [],
    samples_distributed: [],
    sentiment: "Neutral",
    outcomes: "",
    followup_actions: "",
    ai_suggestions: []
  },
  chatHistory: [],
  isLoading: false,
  lastToolCalled: null,
  sessionId: crypto.randomUUID()
};

const interactionSlice = createSlice({
  name: "interaction",
  initialState,
  reducers: {
    updateFormData: (state, action) => {
      const partial = action.payload || {};
      state.formData = { ...state.formData, ...partial };
    },
    addChatMessage: (state, action) => {
      state.chatHistory.push(action.payload);
    },
    setLoading: (state, action) => {
      state.isLoading = Boolean(action.payload);
    },
    setLastTool: (state, action) => {
      state.lastToolCalled = action.payload;
    }
  }
});

export const { updateFormData, addChatMessage, setLoading, setLastTool } =
  interactionSlice.actions;

export default interactionSlice.reducer;

