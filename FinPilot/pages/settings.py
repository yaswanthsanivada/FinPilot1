"""Workspace and account administration page."""
import streamlit as st

from database import (authenticate_user, create_business, get_user_memberships,
                      register_user)


def settings_page():
    st.title("Settings & Administration")

    st.subheader("Workspace")
    with st.form("create_business"):
        name = st.text_input("Business name")
        currency = st.text_input("Base currency", "INR")
        submitted = st.form_submit_button("Create business")
    if submitted:
        try:
            business_id = create_business(name, currency)
            st.success(f"Business created. It has workspace ID {business_id}.")
            st.rerun()
        except ValueError as exc:
            st.error(str(exc))

    st.subheader("Account")
    if st.session_state.get("current_user"):
        user = st.session_state["current_user"]
        st.success(f"Signed in as {user['display_name']} ({user['email']})")
        memberships = get_user_memberships(user["id"])
        st.dataframe(memberships, width="stretch", hide_index=True)
        if st.button("Sign out", width="content"):
            st.session_state.pop("current_user", None)
            st.rerun()
    else:
        mode = st.radio("Account action", ["Sign in", "Register"], horizontal=True)
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        if mode == "Register":
            display_name = st.text_input("Display name")
            role = st.selectbox(
                "Role",
                ["Business Owner", "Administrator", "Finance Manager", "Analyst"],
            )
            if st.button("Register", width="content"):
                try:
                    user_id = register_user(
                        email,
                        display_name,
                        password,
                        int(st.session_state.get("business_id", 1)),
                        role,
                    )
                    st.success(f"Registration complete. User ID: {user_id}")
                except ValueError as exc:
                    st.error(str(exc))
        elif st.button("Sign in", width="content"):
            user = authenticate_user(email, password)
            if user:
                st.session_state["current_user"] = user
                memberships = get_user_memberships(user["id"])
                if memberships:
                    st.session_state["business_id"] = memberships[0]["business_id"]
                st.success("Signed in.")
                st.rerun()
            else:
                st.error("Invalid email or password.")
