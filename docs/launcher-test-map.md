# Launcher test map

Every `tests/test_wrapper.py` case of the six product trees as they stood on
2026-11-16, before the family rename, mapped to a phase of
`docs/launcher-contract.md` and to its destination in the shared core:

- **shared** - becomes a shared launcher test (first occurrence, reference order S, C, X, A, O, P);
- **shared (rewrite)** - becomes a shared test, rewritten for the decision named in the note;
- **shared (duplicate)** - same behavior as an earlier shared test; merged into it, not kept;
- **hook** - tests an agent hook or agent data; stays in the product tree;
- **obsolete** - behavior removed by a contract decision (U2, U4, phase 6);
- **fake engine** - tests the fake engine or the test harness; moves with the shared fake.

The classification is by test name and behavior. Duplicates are detected only
between tests with the same name; family B tests with other names (for example the
attached signal cases, now `test_signal_matrix_is_bounded_in_creation_and_attachment`,
and `test_term_forwarding`) often cover the same behavior and are merged when the
change that implements the core moves them.
The shared case `test_agent_profile_defaults_to_provider_and_needs_setup` covers U1.

This document also maps the current suite: every case of `tests/test_launcher.py`,
`tests/test_wrapper.py`, `tests/test_network_runtime.py` and the
`tests/products/<name>/test_*_agent.py` files is named once or more, from "Shared launcher
cases of the monorepo" on, and every `tests/test_*.py` module is listed under "Other shared
test files".

The "Shared case" column names the current case that covers each "shared" and
"shared (rewrite)" row. A case without a file is in `tests/test_launcher.py`; a file in
parentheses belongs only to the case written directly before it (for example
`tests/test_network_runtime.py`, `tests/common_runtime_cases.py`,
`tests/test_render_docs.py` or `tests/test_setup_wrapper.py`). A "hook" row names the
product case with its file under `tests/products/<name>/`. A cell that starts with
"partly" names the cases that cover part of the behavior and says what no case asserts.
A cell that starts with "removed" names a case that left with its behavior. Many pre-rename tests no longer exist under their name, so every pointer
was checked against the behavior of the case it names; a behavior that no shared case
covers stays a product case in `tests/products/<name>/` and is listed in "Agent product
cases" below.

The shared launcher cases are grouped in one class per phase of `docs/launcher-contract.md`,
named after it, so `-k` selects a phase: `LauncherArgumentTests` (1-2),
`LauncherHostStateTests` (3-4, SELinux labels included), `LauncherMountImageTests` (5),
`LauncherEngineTests` (the session container engine), `LauncherCreationTests` (6, with
`LauncherCreationLifetimeTests`, the lifetime class that runs alone) and
`LauncherShutdownTests` (7). `AgentProfileSettingsTests` holds the profile-driven cases
(settings, hooks, storage and the proxy credential) and `FakeEngineTests` tests the fake
engine and the synthetic installation. A case that spans phases is in the phase of its
first assertion.

| Repository | Test | Phase | Destination | Note | Shared case |
| --- | --- | --- | --- | --- | --- |
| S | `test_help_without_podman_or_side_effects` | 1-2 | shared |  | `test_help_without_podman_or_side_effects` |
| S | `test_missing_mode_defaults_to_offline_and_needs_an_installation` | 1-2 | shared |  | `test_missing_mode_defaults_to_offline_and_needs_an_installation` |
| S | `test_missing_mode_precedes_options_prerequisites_and_other_configuration` | 1-2 | shared |  | `test_missing_mode_precedes_options_prerequisites_and_other_configuration` |
| S | `test_setup_diagnostic_quotes_invoked_symlink_and_runs_from_other_workspace` | 6 | shared |  | `test_setup_diagnostic_quotes_invoked_symlink_and_runs_from_other_workspace` |
| S | `test_network_preflight_rejections_precede_image_operations` | 5 | shared |  | `test_network_preflight_rejections_precede_image_operations` |
| S | `test_maintenance_is_separate_from_runtime_mode` | 5 | shared |  | `test_maintenance_is_separate_from_runtime_mode` |
| S | `test_restricted_unprotected_installation_fails_before_image_operations` | 7 | shared |  | `test_restricted_unprotected_installation_fails_before_image_operations` |
| S | `test_argument_forwarding_and_defaults` | 6 | shared |  | `test_argument_forwarding_and_defaults` |
| S | `test_delegation_only_follows_the_exact_opt_in` | 3-4 | shared |  | `test_leftover_delegation_opt_in_is_refused` |
| S | `test_boolean_forms_and_invalid_values` | 1-2 | shared |  | `test_boolean_forms_and_invalid_values` |
| S | `test_shell_option_is_equivalent` | 1-2 | shared |  | `test_shell_option_is_equivalent` |
| S | `test_workspace_worktree_and_symlink` | 3-4 | shared |  | `test_workspace_worktree_and_symlink` |
| S | `test_read_only_identity_and_no_extra_host_mounts` | 5 | shared |  | `test_read_only_identity_and_no_extra_host_mounts` |
| S | `test_toolchain_command_dispatch` | 5 | shared |  | `test_toolchain_command_dispatch` |
| S | `test_toolchain_library_created_private_and_mounted_read_only` | 6 | shared |  | `test_toolchain_library_created_private_and_mounted_read_only` |
| S | `test_unsafe_toolchain_library_stops_before_engine_operations` | 5 | shared |  | `test_unsafe_toolchain_library_stops_before_engine_operations` |
| S | `test_toolchain_mount_can_be_disabled` | 5 | shared |  | `test_toolchain_mount_can_be_disabled` |
| S | `test_default_toolchain_environment_is_appended` | 5 | shared |  | `test_default_toolchain_environment_is_appended` |
| S | `test_toolchain_variables_and_protected_session_variables` | 5 | shared |  | `test_toolchain_variables_and_protected_session_variables` |
| S | `test_restricted_sessions_declare_the_toolchain_mount` | 5 | shared |  | `test_restricted_sessions_declare_the_toolchain_mount` |
| S | `test_hardening_and_budgets_in_every_mode` | 5 | shared |  | `test_hardening_and_budgets_in_every_mode` |
| S | `test_budget_overrides_and_rejections_precede_engine` | 3-4 | shared |  | `test_budget_overrides_and_rejections_precede_engine` |
| S | `test_budget_rules_match_shared_python_module` | 1-2 | shared |  | `test_budget_rules_match_shared_python_module` |
| S | `test_budgets_follow_delegated_controllers` | 3-4 | shared |  | `test_budgets_follow_delegated_controllers` |
| S | `test_engine_default_secrets_are_masked_in_every_mode` | 5 | shared |  | `test_engine_default_secrets_are_masked_in_every_mode` |
| S | `test_agent_dev_layout_attaches_terminals_in_every_mode` | 6 | shared |  | `test_agent_dev_layout_attaches_terminals_in_every_mode` |
| S | `test_ignored_budgets_stop_before_start_and_remove_owned_container` | 6 | shared |  | `test_ignored_budgets_stop_before_start_and_remove_owned_container` |
| S | `test_lifetime_notice_preserves_status` | 6 | shared |  | `test_lifetime_notice_preserves_status` |
| S | `test_sensitive_workspaces_refused_before_engine` | 3-4 | shared |  | `test_sensitive_workspaces_refused_before_engine` |
| S | `test_wsl_drive_roots_refused_but_subdirectories_accepted` | 3-4 | shared |  | `test_wsl_drive_roots_refused_but_subdirectories_accepted` |
| S | `test_insecure_existing_state_rejected` | 3-4 | shared |  | `test_insecure_existing_state_rejected` |
| S | `test_tty_allocated_for_terminal` | 6 | shared |  | `test_tty_allocated_for_terminal` |
| S | `test_socket_only_required_when_enabled` | 3-4 | shared |  | removed: the variable is read nowhere since host Podman delegation was removed |
| S | `test_socket_engine_must_be_rootless` | 3-4 | shared |  | removed with host Podman delegation |
| S | `test_rootful_and_remote_rejected_local_unix_accepted` | 3-4 | shared |  | `test_rootful_and_remote_rejected_local_unix_accepted` |
| S | `test_build_location_refresh_and_missing_image` | 5 | shared (rewrite) | decision U3, U8 | `test_build_location_refresh_and_missing_image` |
| S | `test_runtime_build_receives_host_ca_only_when_trusted` | 5 | shared |  | `test_runtime_build_receives_host_ca_only_when_trusted` |
| S | `test_build_and_image_inspection_errors` | 5 | shared |  | `test_build_and_image_inspection_errors` |
| S | `test_exit_status_and_owned_cleanup` | 7 | shared |  | `test_exit_status_and_owned_cleanup` |
| S | `test_successful_restart_check_is_informational_and_real_errors_remain` | 6 | shared |  | `test_successful_restart_check_is_informational_and_real_errors_remain` |
| S | `test_cleanup_failure_or_stall_preserves_application_status` | 7 | shared |  | `test_cleanup_failure_or_stall_preserves_application_status` |
| S | `test_ignored_signals_force_owned_removal` | 7 | shared |  | `test_ignored_signals_force_owned_removal` |
| S | `test_stalled_controls_and_repeated_signal_are_bounded` | 7 | shared |  | `test_stalled_controls_and_repeated_signal_are_bounded` |
| S | `test_interrupted_creation_recovers_only_owned_identity` | 7 | shared |  | `test_interrupted_creation_recovers_only_owned_identity` |
| S | `test_interrupted_creation_rejects_foreign_recovery_result` | 7 | shared |  | `test_interrupted_creation_rejects_foreign_recovery_result` |
| S | `test_interrupted_creation_recovery_calls_are_bounded` | 7 | shared |  | `test_interrupted_creation_recovery_calls_are_bounded` |
| S | `test_collision_reconciliation_can_be_interrupted` | 7 | shared |  | `test_collision_reconciliation_can_be_interrupted` |
| S | `test_failed_create_after_id_publication_is_cleaned` | 6 | shared |  | `test_failed_create_after_id_publication_is_cleaned` |
| S | `test_failed_signal_delivery_still_removes_owned_container` | 7 | shared |  | `test_failed_signal_delivery_still_removes_owned_container` |
| S | `test_timeout_prerequisite_and_independent_help` | 3-4 | shared |  | `test_timeout_prerequisite_and_independent_help` |
| S | `test_healthy_build_and_session_outlive_shutdown_budget` | 7 | shared |  | `test_healthy_build_and_session_outlive_shutdown_budget` |
| S | `test_existing_names_and_collision_retry` | 6 | shared |  | `test_existing_names_and_collision_retry` |
| S | `test_create_failure_preserved_without_cleanup_of_other_containers` | 7 | shared |  | `test_create_failure_preserved_without_cleanup_of_other_containers` |
| S | `test_term_forwarding` | 7 | shared |  | `test_term_forwarding` |
| S | `test_launch_verification_fails_before_image_operations` | 5 | shared |  | `test_launch_verification_fails_before_image_operations` |
| S | `test_verification_preserves_exact_record_boundaries_and_status` | 6 | shared (rewrite) | decision U16, U17 | `test_verification_preserves_exact_record_boundaries_and_status` |
| S | `test_delegated_response_rejects_carriage_returns_before_image_operations` | 5 | shared |  | removed with host Podman delegation |
| S | `test_response_validation_composes_with_launch_modes` | 3-4 | shared |  | `test_response_validation_composes_with_launch_modes` |
| S | `test_delegated_cr_response_preserves_query_failure_and_disabled_access` | 3-4 | shared |  | removed with host Podman delegation |
| S | `test_pathless_or_relative_unix_launch_endpoint_rejected_before_query` | 3-4 | shared |  | `test_pathless_or_relative_unix_launch_endpoint_rejected_before_query` |
| S | `test_help_with_pathless_launch_endpoint` | 3-4 | shared |  | `test_help_with_pathless_launch_endpoint` |
| S | `test_shared_state_default_and_override` | 3-4 | shared |  | `test_shared_state_default_and_override` |
| S | `test_state_conflict_fails_without_engine` | 3-4 | shared |  | `test_state_conflict_fails_without_engine` |
| S | `test_state_overlapping_the_workspace_fails_without_engine` | 3-4 | shared |  | `test_state_overlapping_the_workspace_fails_without_engine` |
| S | `test_private_creation_does_not_change_host_command_umask` | 6 | shared |  | `test_private_creation_does_not_change_host_command_umask` |
| S | `test_shell_state_and_history_location` | 3-4 | shared |  | `test_shell_state_and_history_location` |
| S | `test_state_alias_and_configuration_escape` | 3-4 | shared |  | `test_state_alias_and_configuration_escape` |
| S | `test_private_existing_configuration_and_wrong_owner` | 3-4 | shared |  | `test_private_existing_configuration_and_wrong_owner` |
| S | `test_inaccessible_state_and_ignored_permissions` | 3-4 | shared |  | `test_inaccessible_state_and_ignored_permissions` |
| S | `test_socket_disabled_values_skip_delegation_checks` | 3-4 | shared |  | `test_leftover_delegation_opt_in_is_refused` |
| S | `test_socket_precedence_and_remapping` | 3-4 | shared |  | removed with host Podman delegation |
| S | `test_podman5_unix_url_host_socket_is_bound_as_path` | 3-4 | shared |  | removed with host Podman delegation |
| S | `test_socket_fallback_and_invalid_sources` | 3-4 | shared (rewrite) | decision U16 | removed with host Podman delegation |
| S | `test_invalid_delegation_results_gate_explicit_build` | 5 | shared (rewrite) | decision U16 | removed with host Podman delegation |
| S | `test_composition_and_independence_in_both_state_modes` | 3-4 | shared (rewrite) | decision U7 | `test_composition_and_independence_in_both_state_modes` |
| S | `test_disabled_delegation_preserves_host_launch_endpoint` | 3-4 | shared (rewrite) | decision U16, U17 | `test_host_launch_endpoint_is_not_forwarded` |
| S | `test_ca_mount_and_security_policy` | 5 | shared (rewrite) | decision U7 | `test_ca_mount_and_security_policy` |
| S | `test_symlink_invocation_and_native_permissions` | 3-4 | shared |  | `test_symlink_invocation_and_native_permissions` |
| S | `test_collision_exhaustion_and_diagnostic_cleanup` | 7 | shared |  | `test_collision_exhaustion_and_diagnostic_cleanup` |
| S | `test_int_and_hup_forwarding` | 7 | shared |  | `test_int_and_hup_forwarding` |
| C | `test_shipped_inventories_are_exact` | 1-2 | hook |  | `test_shipped_inventories_are_exact` (`tests/products/hull-amber/test_wrapper_agent.py`) |
| C | `test_removed_account_hosts_require_a_separate_profile` | 1-2 | hook |  | `test_removed_account_hosts_require_a_separate_profile` (`tests/products/hull-amber/test_wrapper_agent.py`) |
| C | `test_help_without_podman_or_side_effects` | 1-2 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_missing_network_mode_requires_setup_without_side_effects` | 1-2 | shared (rewrite) | decision U1 | `test_agent_profile_defaults_to_provider_and_needs_setup` |
| C | `test_missing_mode_precedes_options_prerequisites_and_other_configuration` | 1-2 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_setup_diagnostic_quotes_invoked_symlink_and_runs_from_other_workspace` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_network_preflight_rejections_precede_image_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_maintenance_is_separate_from_runtime_mode` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_restricted_unprotected_installation_fails_before_image_operations` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_argument_forwarding_and_defaults` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_four_independent_permission_combinations` | 1-2 | hook |  | `test_four_independent_permission_combinations` (`tests/products/hull-amber/test_wrapper_agent.py`) |
| C | `test_boolean_forms_and_invalid_values` | 1-2 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_shell_does_not_receive_yolo_or_cli_arguments` | 1-2 | shared (rewrite) | decision U14 | `test_shell_mode_skips_the_agent_arguments_and_bypass` |
| C | `test_workspace_worktree_and_symlink` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_read_only_identity_and_no_extra_host_mounts` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_toolchain_command_dispatch` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_toolchain_library_created_private_and_mounted_read_only` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_unsafe_toolchain_library_stops_before_engine_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_toolchain_mount_can_be_disabled` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_default_toolchain_environment_is_appended` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_toolchain_cannot_set_claude_variables` | 5 | shared |  | `test_toolchain_variables_and_protected_session_variables` |
| C | `test_restricted_sessions_declare_the_toolchain_mount` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_hardening_and_budgets_in_every_mode` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_budget_overrides_and_rejections_precede_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_budget_rules_match_shared_python_module` | 1-2 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_budgets_follow_delegated_controllers` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_engine_default_secrets_are_masked_in_every_mode` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_agent_dev_layout_attaches_terminals_in_every_mode` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_ignored_budgets_stop_before_start_and_remove_owned_container` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_lifetime_notice_preserves_status` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_sensitive_workspaces_refused_before_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_wsl_drive_roots_refused_but_subdirectories_accepted` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_proxy_hardening_failure_never_starts_agent` | 5 | shared |  | `test_restricted_hardening_identity_and_proxy_readiness` (`tests/test_network_runtime.py`), `test_bootstrap_failure_after_proxy_setup_cleans_owned_resources` (`tests/test_network_runtime.py`) |
| C | `test_proxy_probe_timeout_and_interruption_clean_only_proxy` | 7 | shared |  | `test_stalled_proxy_cleanup_keeps_exit_status_and_deadline` (`tests/test_network_runtime.py`), `test_interrupted_and_failed_creation_recovers_both_roles` (`tests/test_network_runtime.py`) |
| C | `test_insecure_existing_state_rejected` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_tty_allocated_for_terminal` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_socket_only_required_when_enabled` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_socket_engine_must_be_rootless` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_rootful_and_remote_rejected_local_unix_accepted` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_build_location_refresh_and_missing_image` | 5 | shared (rewrite) | decision U3, U8 | `test_build_location_refresh_and_missing_image` |
| C | `test_runtime_build_receives_host_ca_only_when_trusted` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_build_and_image_inspection_errors` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_exit_status_and_owned_cleanup` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_successful_restart_check_is_informational_and_real_errors_remain` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_cleanup_failure_or_stall_preserves_application_status` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_ignored_signals_force_owned_removal` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_stalled_controls_and_repeated_signal_are_bounded` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_interrupted_creation_recovers_only_owned_identity` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_interrupted_creation_rejects_foreign_recovery_result` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_interrupted_creation_recovery_calls_are_bounded` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_collision_reconciliation_can_be_interrupted` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_failed_create_after_id_publication_is_cleaned` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_failed_signal_delivery_still_removes_owned_container` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_timeout_prerequisite_and_independent_help` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_healthy_build_and_session_outlive_shutdown_budget` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_existing_names_and_collision_retry` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_create_failure_preserved_without_cleanup_of_other_containers` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_term_forwarding` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_launch_verification_fails_before_image_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_verification_preserves_exact_record_boundaries_and_status` | 6 | shared (rewrite) | decision U16, U17 | `test_verification_preserves_exact_record_boundaries_and_status` |
| C | `test_delegated_response_rejects_carriage_returns_before_image_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_response_validation_composes_with_launch_modes` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_delegated_cr_response_preserves_query_failure_and_disabled_access` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_pathless_or_relative_unix_launch_endpoint_rejected_before_query` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_help_with_pathless_launch_endpoint` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_shared_state_default_and_override` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_state_conflict_fails_without_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_state_overlapping_the_workspace_fails_without_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_private_creation_does_not_change_host_command_umask` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_state_alias_and_configuration_escape` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_private_existing_claude_and_wrong_owner` | 3-4 | shared |  | `test_private_existing_configuration_and_wrong_owner` |
| C | `test_inaccessible_state_and_ignored_permissions` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_socket_disabled_values_skip_delegation_checks` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_socket_precedence_and_remapping` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_podman5_unix_url_host_socket_is_bound_as_path` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_socket_fallback_and_invalid_sources` | 3-4 | shared (rewrite) | decision U16 | removed with host Podman delegation |
| C | `test_invalid_delegation_results_gate_explicit_build` | 5 | shared (rewrite) | decision U16 | removed with host Podman delegation |
| C | `test_composition_and_independence_in_both_state_modes` | 3-4 | shared (rewrite) | decision U7 | `test_composition_and_independence_in_both_state_modes` |
| C | `test_disabled_delegation_preserves_host_launch_endpoint` | 3-4 | shared (rewrite) | decision U16, U17 | `test_host_launch_endpoint_is_not_forwarded` |
| C | `test_ca_mount_and_security_policy` | 5 | shared (rewrite) | decision U7 | `test_ca_mount_and_security_policy` |
| C | `test_symlink_invocation_and_native_permissions` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_collision_exhaustion_and_diagnostic_cleanup` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| C | `test_int_and_hup_forwarding` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_help_without_engine_or_state` | 3-4 | shared |  | `test_help_without_podman_or_side_effects`, `test_management_command_help_needs_no_python_engine_or_state` |
| X | `test_help_without_podman_installed` | 7 | shared |  | `test_help_without_podman_or_side_effects` |
| X | `test_valid_launch_engine_without_delegation` | 3-4 | shared |  | `test_host_launch_endpoint_is_not_forwarded` |
| X | `test_explicit_build_and_image_override` | 5 | shared (rewrite) | decision U3 | `test_image_freshness_and_build_arguments` |
| X | `test_builds_receive_the_host_ca_only_when_trusted` | 5 | shared |  | `test_runtime_build_receives_host_ca_only_when_trusted` |
| X | `test_engine_failure_matrix_before_image_operations` | 5 | shared |  | `test_launch_verification_fails_before_image_operations` |
| X | `test_unsupported_contexts` | 3-4 | shared |  | `test_rootful_and_remote_rejected_local_unix_accepted` |
| X | `test_explicit_unix_launch_connection` | 3-4 | shared |  | `test_rootful_and_remote_rejected_local_unix_accepted` |
| X | `test_slash_only_endpoints_rejected_before_podman` | 3-4 | shared |  | `test_pathless_or_relative_unix_launch_endpoint_rejected_before_query` |
| X | `test_verification_normal_terminators_and_socket_spaces` | 3-4 | shared |  | `test_verification_preserves_exact_record_boundaries_and_status` |
| X | `test_extra_launch_records_are_not_trimmed` | 3-4 | shared |  | `test_engine_records_reject_carriage_returns_and_extra_records` |
| X | `test_extra_delegation_records_are_not_trimmed` | 3-4 | shared |  | removed with host Podman delegation |
| X | `test_failed_queries_with_valid_looking_raw_output` | 1-2 | shared |  | `test_verification_preserves_exact_record_boundaries_and_status`, `test_launch_verification_fails_before_image_operations` |
| X | `test_yolo_case_insensitive_and_delegation_independent` | 3-4 | hook |  | `test_yolo_case_insensitive_and_no_socket` (`tests/products/hull-jade/test_wrapper_agent.py`) |
| X | `test_all_names_decimal_bounds_and_listing_error` | 6 | shared |  | partly: `test_existing_names_and_collision_retry` (decimal ordering of the listed names); a failed name listing has no shared case |
| X | `test_root_prefix_and_numeric_upper_bound` | 6 | shared |  | partly: `test_existing_names_and_collision_retry` (numeric suffixes of the listed names); the root prefix and the nine-digit bound have no shared case |
| X | `test_collision_retries_and_exhaustion` | 6 | shared |  | `test_existing_names_and_collision_retry`, `test_collision_exhaustion_and_diagnostic_cleanup` |
| X | `test_creation_and_collision_query_failures` | 6 | shared |  | `test_failed_existence_lookup_is_not_a_release`, `test_create_failure_preserved_without_cleanup_of_other_containers` |
| X | `test_owned_name_is_not_a_collision` | 6 | shared |  | `test_owned_name_behind_a_failed_create_is_not_a_collision` |
| X | `test_interrupted_creation_is_recovered_by_label` | 7 | shared |  | `test_interrupted_creation_recovers_only_owned_identity` |
| X | `test_application_status_and_cleanup_failure` | 7 | shared |  | `test_cleanup_failure_or_stall_preserves_application_status` |
| X | `test_signals_during_creation` | 7 | shared (rewrite) | decision U9 | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| X | `test_permanently_stalled_creation_signal_matrix` | 7 | shared (rewrite) | decision U9 | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| X | `test_interrupted_creation_invalid_identity_and_control_failures` | 7 | shared |  | `test_interrupted_creation_rejects_foreign_recovery_result`, `test_interrupted_creation_recovery_calls_are_bounded` |
| X | `test_stopped_creation_client_is_cancelled` | 6 | shared |  | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| X | `test_unreapable_client_reports_without_waiting` | 7 | shared |  | `test_stalled_controls_and_repeated_signal_are_bounded` |
| X | `test_attached_signals_both_modes` | 7 | shared |  | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| X | `test_stubborn_application_and_stalled_cleanup_are_bounded` | 7 | shared (rewrite) | decision U9 | `test_stalled_controls_and_repeated_signal_are_bounded`, `test_cleanup_failure_or_stall_preserves_application_status` |
| X | `test_terminal_matrix` | 6 | shared |  | `test_tty_allocated_for_terminal` |
| X | `test_pipe_and_file_input_reach_eof` | 6 | shared |  | `test_nonterminal_input_exit_status_and_pty` (`tests/common_runtime_cases.py`) |
| X | `test_image_and_build_status_matrix` | 6 | shared |  | `test_image_freshness_and_build_arguments` |
| X | `test_tmpfs_capacities_and_options` | 5 | shared (rewrite) | decision U7 | `test_composition_and_independence_in_both_state_modes`, `test_profile_may_allow_executable_temporary_storage`, `test_agent_mounts_are_validated_and_applied` |
| X | `test_state_overlapping_the_workspace_fails_without_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_private_state_creation_and_mask` | 6 | shared |  | `test_private_creation_does_not_change_host_command_umask` |
| X | `test_existing_state_relative_symlink_and_spaces` | 3-4 | shared |  | partly: `test_state_alias_and_configuration_escape`, `test_insecure_existing_state_rejected` (a symlinked alias and an insecure existing state) |
| X | `test_invalid_state_before_image_operations` | 5 | shared |  | `test_state_paths_are_checked_before_the_engine` |
| X | `test_inaccessible_state` | 3-4 | shared |  | `test_inaccessible_state_and_ignored_permissions` (extended in `fix-inaccessible-state-diagnostic`: every state directory, prefix and hint) |
| X | `test_wrong_owner_controlled_fixture` | 3-4 | shared |  | `test_private_existing_configuration_and_wrong_owner` |
| X | `test_non_enforcing_modes_controlled_fixture` | 1-2 | shared |  | `test_budgets_follow_delegated_controllers` |
| X | `test_default_state_and_help_with_invalid_state` | 3-4 | shared |  | `test_shared_state_default_and_override`, `test_help_without_podman_or_side_effects` |
| X | `test_socket_override_and_remapped_source` | 3-4 | shared |  | removed with host Podman delegation |
| X | `test_podman5_socket_url_is_reduced_to_its_path` | 3-4 | shared |  | removed with host Podman delegation |
| X | `test_socket_fallbacks_and_symlink` | 3-4 | shared |  | removed with host Podman delegation |
| X | `test_invalid_socket_paths` | 3-4 | shared |  | removed with host Podman delegation |
| X | `test_inaccessible_socket` | 3-4 | shared |  | removed with host Podman delegation |
| X | `test_service_failures_before_image_operations` | 5 | shared |  | `test_launch_verification_fails_before_image_operations` |
| X | `test_permissions_independent_and_exact_opt_in` | 3-4 | hook |  | `test_permissions_and_hardening_independent_of_yolo` (`tests/products/hull-jade/test_wrapper_agent.py`) |
| X | `test_workspace_parent_symlink_and_mount_boundary` | 5 | shared |  | `test_workspace_worktree_and_symlink` |
| X | `test_device_and_secret_mounts_in_every_unrestricted_mode` | 5 | shared |  | `test_engine_default_secrets_are_masked_in_every_mode`, `test_read_only_identity_and_no_extra_host_mounts` |
| X | `test_hardening_and_default_budgets_in_every_mode` | 5 | shared |  | `test_hardening_and_budgets_in_every_mode` |
| X | `test_budget_overrides` | 1-2 | shared |  | `test_budget_overrides_and_rejections_precede_engine` |
| X | `test_invalid_budgets_and_lifetime_rejected_before_engine` | 6 | shared |  | `test_budget_overrides_and_rejections_precede_engine`, `test_boolean_forms_and_invalid_values` |
| X | `test_budget_mismatch_and_inspection_failure_stop_before_start` | 6 | shared |  | `test_ignored_budgets_stop_before_start_and_remove_owned_container` |
| X | `test_budgets_follow_delegated_controllers` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_unverifiable_controller_list_stops_before_state` | 3-4 | shared |  | `test_budgets_follow_delegated_controllers` |
| X | `test_unenforced_budget_present_or_enforced_budget_missing_stops` | 1-2 | shared |  | `test_ignored_budgets_stop_before_start_and_remove_owned_container` |
| X | `test_short_failure_across_a_second_boundary_has_no_lifetime_notice` | 6 | shared |  | `test_lifetime_notice_preserves_status` |
| X | `test_lifetime_argument_and_notice` | 6 | shared |  | `test_lifetime_notice_preserves_status` |
| X | `test_sensitive_workspaces_refused_before_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_wsl_drive_roots` | 3-4 | shared |  | `test_wsl_drive_roots_refused_but_subdirectories_accepted` |
| X | `test_unsafe_workspace_override_is_exact` | 3-4 | shared |  | `test_sensitive_workspaces_refused_before_engine` |
| X | `test_help_documents_hardening` | 5 | shared |  | partly: `test_help_prints_the_rendered_file_with_builtins_only` (the launcher prints the rendered help); no case asserts the hardening paragraph itself |
| X | `test_toolchain_command_dispatch` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_toolchain_library_created_private_and_mounted_read_only` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_unsafe_toolchain_library_stops_before_engine_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_toolchain_mount_can_be_disabled` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_default_toolchain_environment_is_appended` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_toolchain_cannot_set_codex_variables` | 5 | shared (duplicate) | duplicate of C | as the duplicated case |
| X | `test_restricted_sessions_declare_the_toolchain_mount` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| X | `test_missing_mode_stops_before_engine_state_and_other_checks` | 3-4 | shared (rewrite) | decision U1 | `test_missing_mode_precedes_options_prerequisites_and_other_configuration` |
| X | `test_mode_and_delegation_rejections_precede_engine` | 3-4 | shared |  | `test_leftover_delegation_opt_in_is_refused`, `test_mode_values_follow_the_profile` |
| X | `test_help_documents_modes_migration_and_provider_limits` | 5 | shared |  | partly: `test_help_composes_profile_provider_and_agent_parts`, `test_core_help_has_egress_settings_and_direct_modes` (`tests/test_render_docs.py`) (modes and provider limits); the migration paragraph is not asserted |
| X | `test_maintenance_gates_every_build` | 5 | shared |  | `test_maintenance_is_separate_from_runtime_mode`, `test_build_location_refresh_and_missing_image` |
| X | `test_proxy_image_acquisition_requires_maintenance_and_digest` | 5 | shared |  | `test_maintenance_is_separate_from_runtime_mode`, `test_unsafe_policy_and_missing_proxy_image_fail_before_agent` (`tests/test_network_runtime.py`) |
| X | `test_isolated_home_mounts_and_privacy` | 5 | shared |  | `test_isolated_children_are_contained_and_private` |
| X | `test_host_ca_trust_modes` | 5 | shared |  | `test_runtime_build_receives_host_ca_only_when_trusted`, `test_ca_mount_and_security_policy` |
| X | `test_offline_order_arguments_and_status` | 6 | shared |  | `test_restricted_environment_and_application`, `test_guarded_arguments_stdin_status_and_tty_both_state_modes` (`tests/test_network_runtime.py`) |
| X | `test_provider_order_protected_overrides_and_api_key` | 5 | shared (rewrite) | decision U10 (protected overrides stay a hook test) | `test_provider_session_starts_and_stops_the_proxy_with_the_selected_credential`, `test_restricted_environment_and_application` |
| X | `test_api_key_follows_the_policy_authentication_method` | 1-2 | shared (rewrite) | decision U10 | `test_provider_session_starts_and_stops_the_proxy_with_the_selected_credential` |
| X | `test_failed_qualification_stops_before_session_resources` | 1-2 | shared |  | `test_restricted_unprotected_installation_fails_before_image_operations` |
| X | `test_interrupted_restricted_helpers_are_bounded_and_clean_owned_proxy` | 7 | shared |  | `test_interrupted_and_failed_creation_recovers_both_roles` (`tests/test_network_runtime.py`), `test_stalled_proxy_cleanup_keeps_exit_status_and_deadline` (`tests/test_network_runtime.py`) |
| X | `test_setup_entry_point_is_dedicated_and_help_takes_precedence` | 1-2 | shared |  | `test_setup_entry_rejects_pipes_and_mixed_arguments_but_help_is_independent` (`tests/test_setup_wrapper.py`), `test_help_anywhere_wins_over_a_management_command` |
| X | `test_client_stderr_passes_through_the_diagnostics_filter` | 6 | shared |  | `test_successful_restart_check_is_informational_and_real_errors_remain` |
| X | `test_unrestricted_codex_keeps_its_own_sandbox` | 1-2 | hook |  | `test_unrestricted_codex_keeps_its_own_sandbox` (`tests/products/hull-jade/test_wrapper_agent.py`) |
| X | `test_qualification_entry_points` | 1-2 | shared |  | `test_qualification_probe_mounts_its_scratch_state_without_label_checks`, `test_only_managed_restricted_sessions_select_bootstrap_qualification` |
| A | `test_help_without_podman_or_side_effects` | 1-2 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_argument_forwarding_and_defaults` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_four_independent_permission_combinations` | 1-2 | hook |  | `test_approval_bypass_keeps_session_hardening` (`tests/products/hull-cobalt/test_wrapper_agent.py`) |
| A | `test_boolean_forms_and_invalid_values` | 1-2 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_shell_does_not_receive_yolo_or_cli_arguments` | 1-2 | shared (rewrite) | decision U14 | `test_shell_mode_skips_the_agent_arguments_and_bypass` |
| A | `test_workspace_worktree_and_symlink` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_read_only_identity_and_no_extra_host_mounts` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_insecure_existing_state_rejected` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_state_preflight_failures_before_images` | 5 | shared |  | `test_state_paths_are_checked_before_the_engine` |
| A | `test_private_state_symlink_and_scoped_umask` | 3-4 | shared |  | `test_private_creation_does_not_change_host_command_umask` |
| A | `test_delegation_does_not_retarget_launch_connection` | 3-4 | shared |  | `test_host_launch_endpoint_is_not_forwarded` |
| A | `test_explicit_temporary_mount_arguments` | 5 | shared |  | `test_composition_and_independence_in_both_state_modes`, `test_explicit_temporary_mounts_and_lifecycle` (`tests/common_runtime_cases.py`) |
| A | `test_device_and_secret_mounts_in_every_unrestricted_mode` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_tty_allocated_for_terminal` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_socket_only_required_when_enabled` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_socket_engine_must_be_rootless` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_rootful_and_remote_rejected_local_unix_accepted` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_exact_delegation_cli_and_shell` | 3-4 | shared |  | `test_leftover_delegation_opt_in_is_refused` |
| A | `test_complete_socket_response_required` | 3-4 | shared | slash-only host path: lost behavior, fixed in `verify-delegated-socket-path` | removed with host Podman delegation; the variable is read nowhere |
| A | `test_inaccessible_socket_rejected` | 3-4 | shared |  | removed with host Podman delegation |
| A | `test_podman5_socket_url_is_reduced_to_its_path` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_socket_selection_canonicalization_and_host_remapping` | 3-4 | shared |  | removed with host Podman delegation |
| A | `test_relative_existing_and_missing_socket_rejected_before_delegation_query` | 3-4 | shared |  | removed with host Podman delegation |
| A | `test_complete_launch_response_required` | 3-4 | shared |  | `test_response_validation_composes_with_launch_modes` |
| A | `test_launch_endpoint_rejected_before_query` | 3-4 | shared |  | `test_pathless_or_relative_unix_launch_endpoint_rejected_before_query` |
| A | `test_build_location_refresh_and_missing_image` | 5 | shared (rewrite) | decision U3, U8 | `test_build_location_refresh_and_missing_image` |
| A | `test_every_build_requires_exact_maintenance` | 5 | shared |  | `test_maintenance_is_separate_from_runtime_mode`, `test_build_location_refresh_and_missing_image` |
| A | `test_build_and_image_inspection_errors` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_exit_status_and_owned_cleanup` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_existing_names_and_collision_retry` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_create_failure_preserved_without_cleanup_of_other_containers` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_diagnostic_cleanup_all_exit_paths` | 7 | shared |  | `test_exit_status_and_owned_cleanup`, `test_collision_exhaustion_and_diagnostic_cleanup`, `test_ignored_signals_force_owned_removal` |
| A | `test_diagnostic_cleanup_on_startup_signals` | 7 | shared |  | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| A | `test_private_cid_ownership_and_collision_errors` | 6 | shared |  | `test_owned_name_behind_a_failed_create_is_not_a_collision`, `test_creation_records_are_validated` |
| A | `test_owned_name_is_not_a_collision` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_interrupted_creation_is_recovered_by_label` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_creation_signal_ownership_races` | 7 | shared |  | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| A | `test_stalled_creation_cancellation_is_bounded` | 7 | shared |  | `test_interrupted_creation_recovery_calls_are_bounded` |
| A | `test_attached_signal_matrix` | 7 | shared |  | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| A | `test_stubborn_sessions_and_control_failures_are_bounded` | 7 | shared (rewrite) | decision U9 | `test_stalled_controls_and_repeated_signal_are_bounded`, `test_ignored_signals_force_owned_removal` |
| A | `test_application_status_survives_cleanup_failure` | 7 | shared |  | `test_cleanup_failure_or_stall_preserves_application_status` |
| A | `test_timeout_prerequisite_without_help_side_effects` | 3-4 | shared |  | `test_timeout_prerequisite_and_independent_help` |
| A | `test_key_forwarded_by_name_without_value_in_argv` | 5 | shared |  | `test_unrestricted_environment_order_forwarding_and_hooks` |
| A | `test_term_forwarding` | 7 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_hardening_and_default_budgets_in_every_mode` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_budget_overrides` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_invalid_budgets_and_lifetime_rejected_before_engine` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_builds_receive_the_host_ca_only_when_trusted` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_budgets_follow_delegated_controllers` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_unverifiable_controller_list_stops_before_state` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_unenforced_budget_present_or_enforced_budget_missing_stops` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_budget_mismatch_and_inspection_failure_stop_before_start` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_short_failure_across_a_second_boundary_has_no_lifetime_notice` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_lifetime_argument_and_notice` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_sensitive_workspaces_refused_before_engine` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_wsl_drive_roots` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_unsafe_workspace_override_is_exact` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_help_documents_hardening` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_missing_mode_stops_before_engine` | 3-4 | shared (rewrite) | decision U1 | `test_missing_mode_precedes_options_prerequisites_and_other_configuration` |
| A | `test_setup_entry_point_is_dedicated_and_help_takes_precedence` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_client_stderr_passes_through_the_diagnostics_filter` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_mode_state_and_delegation_rejections_precede_engine` | 3-4 | shared |  | `test_leftover_delegation_opt_in_is_refused`, `test_state_paths_are_checked_before_the_engine` |
| A | `test_help_documents_modes_migration_and_provider_limits` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_proxy_image_acquisition_requires_maintenance_and_digest` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_state_choices_and_configuration_directory` | 3-4 | shared (rewrite) | decision U4 | `test_state_alias_and_configuration_escape` |
| A | `test_host_ca_trust` | 5 | shared |  | `test_runtime_build_receives_host_ca_only_when_trusted` |
| A | `test_offline_order_arguments_and_forwarding` | 7 | shared |  | `test_restricted_environment_and_application`, `test_unrestricted_environment_order_forwarding_and_hooks` |
| A | `test_provider_order_and_profile_credentials` | 5 | shared (rewrite) | decision U10 (agent settings stay a hook test) | `test_provider_session_starts_and_stops_the_proxy_with_the_selected_credential`, `test_restricted_environment_and_application` |
| A | `test_unrestricted_keeps_forwarding_without_bus` | 5 | shared (rewrite) | decision U10, U11 | `test_unrestricted_environment_order_forwarding_and_hooks` |
| A | `test_failed_qualification_and_interrupted_helpers_clean_up` | 7 | shared |  | `test_bootstrap_failure_after_proxy_setup_cleans_owned_resources` (`tests/test_network_runtime.py`), `test_interrupted_and_failed_creation_recovers_both_roles` (`tests/test_network_runtime.py`) |
| A | `test_qualification_entry_points` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| A | `test_restricted_credentials_match_the_agent_profile` | 5 | shared |  | `test_provider_session_starts_and_stops_the_proxy_with_the_selected_credential`, `test_audited_agent_mode_uses_restricted_settings_without_provider_credentials` |
| A | `test_toolchain_command_dispatch` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_toolchain_cannot_set_agent_variables` | 5 | shared (duplicate) | duplicate of C | as the duplicated case |
| A | `test_toolchain_library_created_private_and_mounted_read_only` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_unsafe_toolchain_library_stops_before_engine_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_toolchain_mount_can_be_disabled` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_default_toolchain_environment_is_appended` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| A | `test_antigravity_settings_win_over_toolchain_variables` | 5 | hook |  | `test_antigravity_settings_win_over_toolchain_variables` (`tests/products/hull-cobalt/test_runtime_agent.py`) |
| A | `test_restricted_sessions_declare_the_toolchain_mount` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_baseline_fixture` | 1-2 | fake engine |  | - |
| O | `test_help_and_arguments` | 1-2 | shared |  | `test_help_without_podman_or_side_effects`, `test_argument_forwarding_and_defaults` |
| O | `test_modes` | 1-2 | shared |  | `test_mode_values_follow_the_profile` |
| O | `test_launch_validation` | 3-4 | shared |  | `test_response_validation_composes_with_launch_modes` |
| O | `test_exact_delegation_and_remapping` | 3-4 | shared |  | `test_leftover_delegation_opt_in_is_refused` |
| O | `test_podman5_socket_url_is_reduced_to_its_path` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_socket_validation_and_precedence` | 3-4 | shared |  | removed with host Podman delegation |
| O | `test_private_xdg_and_umask` | 5 | hook |  | `test_fixed_xdg_bases_and_unrestricted_layout` (`tests/products/hull-slate/test_wrapper_agent.py`), `test_private_creation_does_not_change_host_command_umask` |
| O | `test_state_files_broken_links_and_resolution` | 3-4 | shared |  | partly: `test_insecure_existing_state_rejected`, `test_state_alias_and_configuration_escape` (an insecure existing state and links escaping the state) |
| O | `test_host_xdg_variables_do_not_relocate_state` | 5 | hook |  | `test_fixed_xdg_bases_and_unrestricted_layout` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_config_override_conflicts_with_isolated_state` | 3-4 | shared |  | `test_state_conflict_fails_without_engine` |
| O | `test_mount_paths_and_boundaries` | 5 | shared |  | `test_read_only_identity_and_no_extra_host_mounts`, `test_guest_storage_refuses_host_shares_and_overlaps` |
| O | `test_device_and_secret_mounts_in_every_unrestricted_mode` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_tmpfs_and_named_environment` | 5 | hook |  | `test_native_variables_by_name` (`tests/products/hull-slate/test_wrapper_agent.py`), `test_isolated_state_keeps_the_guest_cache_and_scratch_directories` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_claude_state_is_never_mounted` | 5 | hook |  | `test_fixed_xdg_bases_and_unrestricted_layout` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_integrations_require_exact_opt_in` | 5 | hook |  | `test_integrations_require_exact_opt_in` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_missing_opted_in_integration_fails_early` | 5 | hook |  | `test_missing_integration_stops_before_engine` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_provider_profiles` | 5 | hook |  | `test_provider_variable_sets_in_unrestricted_mode` (`tests/products/hull-slate/test_wrapper_agent.py`), `test_provider_credentials_via_env_vars_and_provider_selector` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_unsupported_provider_fails_early` | 5 | hook |  | `test_provider_variable_sets_in_unrestricted_mode` (`tests/products/hull-slate/test_wrapper_agent.py`), `test_provider_selector_in_provider_mode_omits_openai_base_url` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_unselected_provider_forwards_nothing_and_notifies` | 5 | hook |  | `test_offline_forwards_no_provider_variable` (`tests/products/hull-slate/test_wrapper_agent.py`), `test_unrestricted_credentials_only_by_name` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_extra_environment_names` | 6 | shared (rewrite) | decision U5, U13 | `test_agent_environment_cannot_set_core_names` |
| O | `test_home_layout` | 5 | shared |  | `test_shell_state_and_history_location`, `test_isolated_children_are_contained_and_private` |
| O | `test_deprecated_shim` | 1-2 | obsolete |  | - |
| O | `test_labels_use_common_namespace` | 6 | obsolete |  | - |
| O | `test_image_and_ignored_version_variables` | 5 | shared (rewrite) | decision IMAGE refusal kept, U2 notices removed | `test_image_freshness_and_build_arguments` |
| O | `test_isolated_state_directory` | 3-4 | shared |  | `test_isolated_children_are_contained_and_private` |
| O | `test_budgets` | 1-2 | shared |  | `test_hardening_and_budgets_in_every_mode` |
| O | `test_budget_inspection_failures` | 6 | shared |  | `test_ignored_budgets_stop_before_start_and_remove_owned_container` |
| O | `test_budgets_follow_delegated_controllers` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_unverifiable_controller_list_stops_before_state` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_unenforced_budget_present_or_enforced_budget_missing_stops` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_builds_receive_the_host_ca_only_when_trusted` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_short_failure_across_a_second_boundary_has_no_lifetime_notice` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_lifetime` | 6 | shared |  | `test_lifetime_notice_preserves_status` |
| O | `test_sensitive_workspaces` | 3-4 | shared |  | `test_sensitive_workspaces_refused_before_engine` |
| O | `test_yolo_switch` | 1-2 | hook |  | `test_yolo_sets_the_permission_outside_shell_mode` (`tests/products/hull-slate/test_wrapper_agent.py`) |
| O | `test_image_inspection_and_build` | 5 | shared |  | `test_build_and_image_inspection_errors` |
| O | `test_stalled_creation_cancellation_is_bounded` | 7 | shared (duplicate) | duplicate of A | as the duplicated case |
| O | `test_attached_signal_matrix` | 7 | shared (duplicate) | duplicate of A | as the duplicated case |
| O | `test_stubborn_sessions_and_control_failures_are_bounded` | 7 | shared (rewrite) | decision U9 | `test_stalled_controls_and_repeated_signal_are_bounded`, `test_ignored_signals_force_owned_removal` |
| O | `test_application_status_survives_cleanup_failure` | 7 | shared (duplicate) | duplicate of A | as the duplicated case |
| O | `test_owned_name_is_not_a_collision` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_names_failures_and_owned_records` | 6 | shared |  | `test_existing_names_and_collision_retry`, `test_creation_records_are_validated` |
| O | `test_creation_signals` | 7 | shared |  | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| O | `test_tty_and_mixed_streams` | 6 | shared |  | `test_tty_allocated_for_terminal`, `test_nonterminal_input_exit_status_and_pty` (`tests/common_runtime_cases.py`) |
| O | `test_toolchain_command_dispatch` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_toolchain_library_created_private_and_mounted_read_only` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_unsafe_toolchain_library_stops_before_engine_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_toolchain_mount_can_be_disabled` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_default_toolchain_environment_is_appended` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_restricted_sessions_declare_the_toolchain_mount` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| O | `test_toolchain_cannot_override_protected_variables` | 5 | shared |  | `test_toolchain_variables_and_protected_session_variables` |
| O | `test_toolchain_cannot_set_agent_variables` | 5 | shared (duplicate) | duplicate of C | as the duplicated case |
| O | `test_missing_mode_stops_before_engine_state_and_other_checks` | 3-4 | shared (rewrite) | decision U1 | `test_missing_mode_precedes_options_prerequisites_and_other_configuration` |
| O | `test_mode_and_delegation_rejections_precede_engine` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_help_documents_modes_migration_and_provider_limits` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_maintenance_gates_every_build` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_proxy_image_acquisition_requires_maintenance_and_digest` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_host_ca_trust_modes` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_offline_order_arguments_and_status` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_provider_order_credentials_and_protected_values` | 5 | shared (rewrite) | decision U10 (OpenCode flags stay a hook test) | `test_provider_session_starts_and_stops_the_proxy_with_the_selected_credential`, `test_restricted_environment_and_application` |
| O | `test_restricted_modes_reserve_network_variables` | 1-2 | shared |  | `test_agent_environment_cannot_set_core_names`, `test_restricted_environment_and_application` |
| O | `test_failed_qualification_stops_before_session_resources` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_interrupted_restricted_helpers_are_bounded_and_clean_owned_proxy` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_qualification_entry_points` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_restricted_credentials_match_the_agent_profile` | 5 | shared (duplicate) | duplicate of A | as the duplicated case |
| O | `test_setup_entry_point_is_dedicated_and_help_takes_precedence` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_client_stderr_passes_through_the_diagnostics_filter` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| O | `test_session_names_the_effective_configuration_directory` | 6 | shared |  | `test_shared_state_default_and_override` |
| P | `test_fixture_rejects_unknown_and_preserves_records` | 3-4 | fake engine |  | - |
| P | `test_help_without_engine_or_state` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_help_without_podman_installed` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_valid_launch_engine_without_delegation` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_engine_failure_matrix_before_image_operations` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_unsupported_contexts` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_explicit_unix_launch_connection` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_slash_only_endpoints_rejected_before_podman` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_verification_normal_terminators_and_socket_spaces` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_extra_launch_records_are_not_trimmed` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_extra_delegation_records_are_not_trimmed` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_failed_queries_with_valid_looking_raw_output` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_all_names_decimal_bounds_and_listing_error` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_collision_retries_and_exhaustion` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_creation_and_collision_query_failures` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_owned_name_is_not_a_collision` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_interrupted_creation_is_recovered_by_label` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_application_status_and_cleanup_failure` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_signals_during_creation` | 7 | shared (rewrite) | decision U9 | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| P | `test_permanently_stalled_creation_signal_matrix` | 7 | shared (rewrite) | decision U9 | `test_signal_matrix_is_bounded_in_creation_and_attachment` |
| P | `test_interrupted_creation_invalid_identity_and_control_failures` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_stopped_creation_client_is_cancelled` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_unreapable_client_reports_without_waiting` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_attached_signals_both_modes` | 7 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_stubborn_application_and_stalled_cleanup_are_bounded` | 7 | shared (rewrite) | decision U9 | `test_stalled_controls_and_repeated_signal_are_bounded`, `test_cleanup_failure_or_stall_preserves_application_status` |
| P | `test_terminal_matrix` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_pipe_and_file_input_reach_eof` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_image_and_build_status_matrix` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_private_state_creation_and_mask` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_invalid_state_before_image_operations` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_inaccessible_state` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_wrong_owner_controlled_fixture` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_non_enforcing_modes_controlled_fixture` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_socket_override_and_remapped_source` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_podman5_socket_url_is_reduced_to_its_path` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_socket_fallbacks_and_symlink` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_invalid_socket_paths` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_inaccessible_socket` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_service_failures_before_image_operations` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_modes_image_override_and_native_help` | 5 | shared |  | `test_mode_values_follow_the_profile`, `test_help_composes_profile_provider_and_agent_parts`, `test_image_freshness_and_build_arguments` |
| P | `test_help_missing_version_and_runtime` | 1-2 | hook |  | `test_help_documents_the_agent_variables_and_the_provider_hosts` (`tests/products/hull-quartz/test_wrapper_agent.py`) |
| P | `test_exact_delegation_and_connection_forwarding` | 7 | shared |  | `test_leftover_delegation_opt_in_is_refused` |
| P | `test_physical_state_both_directories_and_readonly` | 3-4 | shared |  | `test_composition_and_independence_in_both_state_modes`, `test_read_only_state_mounts_existing_directories_read_only` |
| P | `test_workspace_parent_identity_tmpfs_and_controls` | 5 | shared |  | `test_workspace_worktree_and_symlink`, `test_hardening_and_budgets_in_every_mode` |
| P | `test_hash_inspection_build_inputs_and_failures` | 5 | shared |  | `test_agent_build_inputs_join_the_hash`, `test_build_and_image_inspection_errors` |
| P | `test_dedicated_home_layout` | 5 | shared |  | `test_shell_state_and_history_location`, `test_isolated_children_are_contained_and_private` |
| P | `test_isolated_state_directory` | 3-4 | shared (duplicate) | duplicate of O | as the duplicated case |
| P | `test_prefix_fallback_identity_records_and_attempt_environment` | 6 | shared |  | partly: `test_each_attempt_names_itself_and_reads_no_stdin`, `test_creation_records_are_validated`; the prefix fallback has no shared case |
| P | `test_build_cannot_consume_session_input` | 5 | shared |  | `test_healthy_build_and_session_outlive_shutdown_budget` |
| P | `test_missing_successful_cid_reports_unresolved` | 6 | shared |  | partly: `test_owned_name_behind_a_failed_create_is_not_a_collision` (the unresolved outcome behind a failed create), `test_creation_records_are_validated` |
| P | `test_runtime_runner_prerequisites_and_smoke_image_guard` | 5 | fake engine |  | - |
| P | `test_retained_editors_gitconfig_and_secrets` | 5 | hook |  | `test_host_gitconfig_is_never_mounted` (`tests/products/hull-quartz/test_wrapper_agent.py`) |
| P | `test_gitconfig_requires_exact_opt_in` | 5 | hook |  | `test_host_gitconfig_is_never_mounted` (`tests/products/hull-quartz/test_wrapper_agent.py`) |
| P | `test_gitconfig_opt_in_without_regular_file` | 5 | hook |  | `test_host_gitconfig_is_never_mounted` (`tests/products/hull-quartz/test_wrapper_agent.py`) |
| P | `test_gitconfig_deprecated_alias` | 5 | obsolete |  | - |
| P | `test_suite_leaves_no_scratch_directories` | 1-2 | fake engine |  | - |
| P | `test_common_names_and_deprecated_aliases` | 1-2 | obsolete |  | - |
| P | `test_yolo_has_no_effect` | 1-2 | hook |  | `test_yolo_notice_only_for_enabled_values` (`tests/products/hull-quartz/test_wrapper_agent.py`) |
| P | `test_budget_validation` | 1-2 | shared |  | `test_budget_overrides_and_rejections_precede_engine` |
| P | `test_device_and_secret_mounts_in_every_unrestricted_mode` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_budgets_follow_delegated_controllers` | 3-4 | shared (duplicate) | duplicate of S | as the duplicated case |
| P | `test_unverifiable_controller_list_stops_before_state` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_unenforced_budget_present_or_enforced_budget_missing_stops` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_budget_inspection` | 6 | shared |  | `test_ignored_budgets_stop_before_start_and_remove_owned_container` |
| P | `test_short_failure_across_a_second_boundary_has_no_lifetime_notice` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_lifetime_notice` | 6 | shared |  | `test_lifetime_notice_preserves_status` |
| P | `test_sensitive_workspaces` | 3-4 | shared (duplicate) | duplicate of O | as the duplicated case |
| P | `test_toolchain_command_dispatch` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| P | `test_toolchain_cannot_set_agent_variables` | 5 | shared (duplicate) | duplicate of C | as the duplicated case |
| P | `test_toolchain_library_created_private_and_mounted_read_only` | 6 | shared (duplicate) | duplicate of S | as the duplicated case |
| P | `test_unsafe_toolchain_library_stops_before_engine_operations` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| P | `test_toolchain_mount_can_be_disabled` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| P | `test_default_toolchain_environment_is_appended` | 5 | shared (duplicate) | duplicate of S | as the duplicated case |
| P | `test_restricted_sessions_declare_the_toolchain_mount_and_keep_pi_settings` | 5 | hook |  | `test_restricted_application_and_settings` (`tests/products/hull-quartz/test_wrapper_agent.py`), `test_restricted_sessions_declare_the_toolchain_mount` |
| P | `test_setup_entry_point_is_dedicated_and_help_takes_precedence` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_client_stderr_passes_through_the_diagnostics_filter` | 6 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_missing_mode_and_removed_network_stop_before_engine` | 3-4 | obsolete |  | - |
| P | `test_mode_and_delegation_rejections_precede_engine` | 3-4 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_help_documents_modes_migration_and_provider_limits` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_maintenance_gates_every_build` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_builds_receive_the_host_ca_only_when_trusted` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_invalid_ca_bundle_stops_build_only_before_image_operations` | 5 | shared |  | `test_ca_mount_and_security_policy` |
| P | `test_build_only_refresh` | 5 | shared |  | `test_build_only_operation_builds_and_exits` |
| P | `test_proxy_image_acquisition_requires_maintenance_and_digest` | 5 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_config_override_session_value_and_host_ca` | 5 | shared |  | `test_shared_state_default_and_override`, `test_ca_mount_and_security_policy` |
| P | `test_offline_order_arguments_and_forwarding` | 7 | shared (duplicate) | duplicate of A | as the duplicated case |
| P | `test_provider_order_and_profile_credentials` | 5 | shared (rewrite) | decision U10 (agent settings stay a hook test) | `test_provider_session_starts_and_stops_the_proxy_with_the_selected_credential`, `test_restricted_environment_and_application` |
| P | `test_unrestricted_keeps_forwarding` | 5 | shared (rewrite) | decision U10, U11 | `test_unrestricted_environment_order_forwarding_and_hooks` |
| P | `test_failed_qualification_and_interrupted_helpers_clean_up` | 7 | shared (duplicate) | duplicate of A | as the duplicated case |
| P | `test_qualification_entry_points` | 1-2 | shared (duplicate) | duplicate of X | as the duplicated case |
| P | `test_restricted_credentials_match_the_agent_profile` | 5 | shared (duplicate) | duplicate of A | as the duplicated case |

## Shared launcher cases of the monorepo

Cases of `tests/test_launcher.py` (and `test_agents_dir_opt_in_mounts_read_only` of `tests/test_wrapper.py`)
whose behavior no pre-rename wrapper test covered: the monorepo added it, or rewrote it with the core.
The class column is the `-k` selection; the phase is that of `docs/launcher-contract.md`, or `engine`,
`profile` and `harness` for the engine, the fixture profile and the fake engine.

### Help, version and entry

Phases 1-2: what the entry answers before it needs Python, the engine or any state.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_help_prints_the_rendered_file_with_builtins_only` | `LauncherArgumentTests` | 1-2 | `--hull-help` prints the help file rendered at assembly, using shell builtins only |
| `test_help_stops_when_its_file_is_missing` | `LauncherArgumentTests` | 1-2 | a missing `help/main.txt` stops `--hull-help`, alone or after `--hull-build` |
| `test_management_command_help_needs_no_python_engine_or_state` | `LauncherArgumentTests` | 1-2 | the `help` and `--help` forms of the `toolchain`, `mirror`, `acl`, `local`, `netlog` and `cache` topics print their rendered file with no Python, engine call or state |
| `test_help_forms_with_other_arguments_reach_the_module` | `LauncherArgumentTests` | 1-2 | `help` with further arguments after a management command reaches that command, which prints its own usage |
| `test_help_anywhere_wins_over_a_management_command` | `LauncherArgumentTests` | 1-2 | `--hull-help` after `--hull-toolchain` prints the main help |
| `test_version_without_podman_or_side_effects` | `LauncherArgumentTests` | 1-2 | `--hull-version` prints `<name> <version>` with no Podman, engine call or state |
| `test_version_fails_closed_when_missing_or_malformed` | `LauncherArgumentTests` | 1-2 | `--hull-version` stops on a missing or malformed `VERSION` file |
| `test_setup_guidance_from_the_macos_entry_names_the_mac_step` | `LauncherArgumentTests` | 1-2 | a restricted launch without setup, started by the macOS entry, names the Mac setup step |
| `test_tmpdir_with_delimiters_or_workspace_overlap_refused` | `LauncherArgumentTests` | 1-2 | `TMPDIR` with a colon or comma, or inside the workspace, is refused |

### SELinux labeling and release staging

Phases 3-5: what a launch labels and stages on an SELinux engine.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_selinux_launch_labels_only_the_directories_it_creates` | `LauncherHostStateTests` | 3-4 | a launch labels only the directories it creates |
| `test_selinux_launch_accepts_labeled_and_fixed_context_directories` | `LauncherHostStateTests` | 3-4 | existing directories that are labeled or carry a fixed context are accepted |
| `test_selinux_launch_refuses_existing_unlabeled_directories` | `LauncherHostStateTests` | 3-4 | existing unlabeled directories are refused, not relabeled |
| `test_selinux_launch_stops_when_a_new_directory_cannot_be_labeled` | `LauncherHostStateTests` | 3-4 | a new directory that cannot be labeled stops the launch |
| `test_selinux_launch_labels_its_session_directory_before_any_session_file` | `LauncherHostStateTests` | 3-4 | the session directory is labeled before any session file exists |
| `test_engines_without_selinux_query_and_change_no_label` | `LauncherHostStateTests` | 3-4 | an engine without SELinux is queried and no label changes |
| `test_qualification_probe_mounts_its_scratch_state_without_label_checks` | `LauncherHostStateTests` | 3-4 | the qualification probe mounts its own scratch state with no label checks |
| `test_restricted_launches_stage_release_files_beside_the_release` | `LauncherMountImageTests` | 5 | restricted sessions mount staged release files beside the release |
| `test_selinux_host_ca_is_staged_for_sessions_engines_and_builds` | `LauncherMountImageTests` | 5 | the host CA bundle is staged for sessions, engines and builds on an SELinux engine |

### Storage, cache, scratch and state

Phases 3-5 and the profile: the four storage classes, the project cache and scratch directories, `<P>_AGENTS_DIR`, the trusted mirror cache and the host sandbox directory.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_storage_classes_project_isolation_readonly_scratch_and_noexec_warning` | `LauncherMountImageTests` | 5 | the four storage classes are isolated per project, honor read-only state, and warn when scratch is `noexec` |
| `test_isolated_children_are_contained_and_private` | `LauncherHostStateTests` | 3-4 | every child of the isolated home and of the CA mount parent stays contained and private |
| `test_read_only_state_mounts_existing_directories_read_only` | `LauncherHostStateTests` | 3-4 | read-only state mounts existing directories read-only and creates none |
| `test_host_sandbox_dir_default_shared_and_readonly_mounts` | `LauncherHostStateTests` | 3-4 | the host sandbox directory defaults to the shared root and its mounts are read-only |
| `test_host_verified_drvfs_admission_and_fail_closed_in_core_sh` | `LauncherHostStateTests` | 3-4 | a host-verified `drvfs` root is admitted, and an unverified one fails closed |
| `test_canonical_project_path_matches_acl_table` | `LauncherHostStateTests` | 3-4 | the core and `setup/acl.py` canonicalize a project path alike |
| `test_guest_storage_refuses_host_shares_and_overlaps` | `LauncherHostStateTests` | 3-4 | guest cache and state storage refuses host shares and overlaps |
| `test_scratch_reconcile_reclaims_dead_and_preserves_live_and_foreign_pidns` | `LauncherHostStateTests` | 3-4 | scratch reconciliation reclaims dead sessions and keeps live ones and those of another PID namespace |
| `test_unrestricted_launch_without_python_computes_project_cache_and_scratch` | `LauncherHostStateTests` | 3-4 | an unrestricted launch computes the project cache and scratch paths without Python |
| `test_trusted_mirror_cache_wiring_readonly_selinux_and_agent_isolation` | `LauncherHostStateTests` | 3-4 | the trusted mirror cache is wired to the proxy, read-only where required, labeled on SELinux and isolated from the agent |
| `test_centralized_agents_dir_opt_in_and_early_validation` | `AgentProfileSettingsTests` | profile | `<P>_AGENTS_DIR` mounts the global skills directory read-only only for the exact value `1`, and validates it early |
| `test_agents_dir_opt_in_mounts_read_only` | `WrapperTests` (`tests/test_wrapper.py`) | 3-5 | the reference shell mounts the global skills directory read-only on the same opt-in |
| `test_profile_cache_dirs_scratch_dirs_depth_order_readonly_skip_and_selinux` | `AgentProfileSettingsTests` | profile | profile cache and scratch directories nest in depth order, skip read-only state and label on SELinux |
| `test_restricted_preflight_passes_guest_writable_and_mount_targets` | `AgentProfileSettingsTests` | profile | the restricted preflight passes the guest-writable paths and the mount targets to the protected check |
| `test_ephemeral_scratch_home_precreates_nested_mountpoints_before_create` | `AgentProfileSettingsTests` | profile | an ephemeral scratch home pre-creates nested mount points before the container is created |
| `test_agent_mounts_are_validated_and_applied` | `AgentProfileSettingsTests` | profile | hook mounts and tmpfs entries are validated and applied |
| `test_profile_may_allow_executable_temporary_storage` | `AgentProfileSettingsTests` | profile | a profile may allow executable temporary storage |

### Egress modes and management commands

Phase 5 and 7: the `mirror`, `audited`, `acl`, `local` and `netlog` surfaces of the launcher.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_mirror_command_dispatch` | `LauncherMountImageTests` | 5 | `--hull-mirror` runs the mirror module and must come first |
| `test_acl_command_dispatch` | `LauncherMountImageTests` | 5 | `--hull-acl` runs the ACL module and must come first |
| `test_local_command_dispatch` | `LauncherMountImageTests` | 5 | `--hull-local` runs the local endpoint module and must come first |
| `test_offline_default_ignores_mirror_selection` | `LauncherMountImageTests` | 5 | the offline default ignores a mirror selection |
| `test_explicit_mirror_uses_restricted_entry_with_the_connect_frontend` | `LauncherMountImageTests` | 5 | `mirror` mode starts a restricted session with the CONNECT frontend |
| `test_explicit_audited_mode_uses_mirror_entry_snapshots_and_netlog` | `LauncherMountImageTests` | 5 | `audited` mode uses the mirror entry snapshots and the traffic log |
| `test_audited_requires_runtime_and_image_before_engine_queries` | `LauncherMountImageTests` | 5 | `audited` needs the runtime directory and the egress image before any engine query |
| `test_audited_agent_mode_uses_restricted_settings_without_provider_credentials` | `AgentProfileSettingsTests` | profile | an agent in `audited` mode gets the restricted settings and no provider credential |
| `test_engine_proxy_environment_follows_the_runtime_mode` | `AgentProfileSettingsTests` | profile | the session engine gets proxy variables that follow the runtime mode |
| `test_project_acls_are_announced_and_snapshotted_at_launch` | `LauncherMountImageTests` | 5 | project ACLs are announced and snapshotted at launch |
| `test_offline_launch_reports_inactive_acls_without_a_gateway` | `LauncherMountImageTests` | 5 | an offline launch reports stored ACLs as inactive and starts no gateway |
| `test_local_endpoints_are_snapshotted_announced_and_bound` | `LauncherMountImageTests` | 5 | local endpoints are snapshotted, announced and bound into the session |
| `test_offline_launch_reports_inactive_local_endpoints` | `LauncherMountImageTests` | 5 | an offline launch reports stored local endpoints as inactive |
| `test_unrestricted_launch_reads_no_local_endpoints` | `LauncherMountImageTests` | 5 | an unrestricted launch reads no local endpoint store |
| `test_unsafe_local_store_stops_an_egress_launch_before_the_agent` | `LauncherMountImageTests` | 5 | an unsafe local endpoint store stops an egress launch before the agent |
| `test_traffic_log_is_retained_rotated_and_shown_after_shutdown` | `LauncherShutdownTests` | 7 | the traffic log is retained, rotated and shown after shutdown |
| `test_netlog_selects_running_or_retained_sessions_and_follow_stops_at_session_end` | `LauncherShutdownTests` | 7 | `--hull-netlog` selects a running or retained session, and `--follow` ends with the session |
| `test_denied_summary_reads_the_retained_log_without_an_engine` | `LauncherShutdownTests` | 7 | `--hull-netlog --denied` summarizes a retained log with no engine |
| `test_traffic_log_retention_failure_keeps_the_exit_status` | `LauncherShutdownTests` | 7 | a traffic log retention failure keeps the application exit status |

### Bounded engine queries

Phase 7: a stalled engine call never blocks shutdown.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_stalled_read_only_query_is_bounded` | `LauncherShutdownTests` | 7 | a stalled read-only engine query ends within its bound |

### Managed bootstrap qualification

Phase 5: which launches run the bootstrap qualification.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_only_managed_restricted_sessions_select_bootstrap_qualification` | `LauncherMountImageTests` | 5 | only a managed restricted session runs `qualify.py bootstrap`; direct sessions run `qualify.py check` |

### Toolchain state

Phase 5: the state directories of a toolchain recipe.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_toolchain_state_is_mounted_at_native_paths_in_shared_state` | `LauncherMountImageTests` | 5 | shared state mounts toolchain state at its native paths |
| `test_toolchain_state_needs_the_library` | `LauncherMountImageTests` | 5 | toolchain state needs the toolchain library |
| `test_isolated_state_persists_toolchain_state_in_the_home` | `LauncherMountImageTests` | 5 | an isolated home persists toolchain state inside the home |
| `test_readonly_state_mounts_existing_toolchain_state_only` | `LauncherMountImageTests` | 5 | read-only state mounts only the toolchain state that exists |
| `test_unsafe_toolchain_state_directories_stop_the_launch` | `LauncherMountImageTests` | 5 | unsafe state directories stop the launch |
| `test_toolchain_state_conflicts_stop_the_launch_and_name_every_conflict` | `LauncherMountImageTests` | 5 | a state path that overlaps a product path stops the launch and every conflict is named |
| `test_toolchain_state_conflicts_with_an_optional_hook_mount` | `AgentProfileSettingsTests` | profile | a state path that overlaps an optional hook mount is refused |

### Process limit fallback and engine budgets

Phases 5-6 and the engine: the process rlimit step and the budgets of the session engine.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_process_rlimit_step_wraps_the_entry_program` | `LauncherCreationTests` | 6 | on the rlimit fallback the session adds no `--ulimit` and starts its entry program after the fixed first-process step, unrestricted and offline |
| `test_process_rlimit_step_wraps_the_agent_program_and_the_proxy` | `AgentProfileSettingsTests` | profile | the same step wraps the agent program and the proxy |
| `test_engine_budgets_scale_with_the_sandbox_and_warn_when_adjusted` | `LauncherEngineTests` | engine | engine budgets scale with the sandbox and a floor adjustment is announced |
| `test_engine_process_rlimit_is_verified_before_the_session` | `LauncherEngineTests` | engine | the process rlimit of the engine is verified before the session starts |
| `test_engine_cgroup_delegation_state_is_reported` | `LauncherEngineTests` | engine | the cgroup delegation state of the engine is reported, and an ineligible one is announced |

### Names, retries and image bases

Phase 6: container names, released names and native bases.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_old_option_prefix_has_no_special_meaning` | `LauncherCreationTests` | 6 | an option with the pre-rename prefix is an ordinary session argument |
| `test_container_under_a_pre_rename_prefix_is_left_untouched` | `LauncherCreationTests` | 6 | a container under a pre-rename name prefix is never touched |
| `test_each_attempt_names_itself_and_reads_no_stdin` | `LauncherCreationTests` | 6 | each `create` attempt carries its own `CONTAINER_NAME` and reads no standard input |
| `test_released_name_is_created_once_more` | `LauncherCreationTests` | 6 | a name released by another session before the lookup is created again |
| `test_name_removed_between_the_lookups_is_released` | `LauncherCreationTests` | 6 | a name removed between the two lookups counts as released |
| `test_name_released_twice_reports_the_failure` | `LauncherCreationTests` | 6 | a name released twice reports the failure |
| `test_failed_existence_lookup_is_not_a_release` | `LauncherCreationTests` | 6 | a failed existence lookup is not a release |
| `test_build_rejects_non_native_base_before_starting` | `LauncherMountImageTests` | 5 | a build refuses a base that is not native to the host before it starts |

### Profile settings and hooks

Phases 1-6: the cases that run the fixture agent profile against the core.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_shell_profile_defaults_to_offline` | `AgentProfileSettingsTests` | profile | a profile without authentication methods defaults to `offline` |
| `test_explicit_provider_mode_names_missing_settings` | `AgentProfileSettingsTests` | profile | an explicit `provider` launch names the settings setup has not saved |
| `test_mode_values_follow_the_profile` | `AgentProfileSettingsTests` | profile | the accepted mode values follow the profile |
| `test_settings_are_validated_before_any_engine_call` | `AgentProfileSettingsTests` | profile | saved settings are validated before any engine call |
| `test_agent_validate_runs_after_settings_with_the_mode` | `AgentProfileSettingsTests` | profile | `agent_validate` runs after the settings, with the mode |
| `test_restricted_environment_and_application` | `AgentProfileSettingsTests` | profile | a restricted agent session drops a listed variable it reserves (`HTTPS_PROXY`) with an announcement, sets the fixed values of the hook and runs the agent command with the mode and the arguments of the user |
| `test_revisions_module_is_hashed_once_whichever_hook_declares_it` | `AgentProfileSettingsTests` | profile | `network/revisions.py` joins the build inputs hash once, whichever hook declares it |

### Fake engine and synthetic installation

The harness itself.

| Test | Class | Phase | Covers |
| --- | --- | --- | --- |
| `test_records_match_json_dumps` | `FakeEngineTests` | harness | fake engine records match `json.dumps` |
| `test_json_responses_are_canonical` | `FakeEngineTests` | harness | its JSON responses are canonical |
| `test_unknown_command_fails` | `FakeEngineTests` | harness | an unknown engine command fails with exit status 99 |
| `test_startup_imports_nothing_beyond_the_interpreter` | `FakeEngineTests` | harness | a launch imports nothing beyond the interpreter |
| `test_synthetic_install_binds_proxy_socket_under_deep_path_exceeding_af_unix_limit` | `FakeEngineTests` | harness | a synthetic installation binds the proxy socket under a path longer than the `AF_UNIX` limit |

## Agent product cases

Every case of the seven agent products under `tests/products/<name>/`, which run only in that product's
assembled test tree through `tools/product-tests.py` and reuse the shared core. Product letters follow
"Runtime cases": C `hull-amber`, X `hull-jade`, A `hull-cobalt`, O `hull-slate`, P `hull-quartz` and
R `hull-opal`. `tests/products/<name>/test_runtime_agent.py` and `test_network_runtime_agent.py` are
mapped in "Runtime cases" and "Network runtime cases" below.

### Wrapper cases

The `test_wrapper_agent.py` file of each product: its hooks, its protected arguments and its credentials.

#### hull-amber

`tests/products/hull-amber/test_wrapper_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_shipped_inventories_are_exact` | `AccountInventoryTests` | the shipped account and API host inventories are exact |
| `test_removed_account_hosts_require_a_separate_profile` | `AccountInventoryTests` | an account host removed from the inventory is reachable only through a separate profile |
| `test_help_documents_the_approval_bypass` | `WrapperTests` | help documents the approval bypass |
| `test_four_independent_permission_combinations` | `WrapperTests` | the state mode and the approval bypass combine independently |
| `test_bypass_precedes_claude_arguments_and_never_reaches_the_shell` | `WrapperTests` | the bypass flag precedes the agent arguments and never reaches `--hull-shell` |
| `test_invalid_bypass_value_stops_before_the_engine` | `WrapperTests` | an invalid bypass value stops before any engine call |
| `test_unrestricted_sessions_get_no_provider_settings_or_api_key` | `WrapperTests` | an unrestricted session gets no provider settings and no API key |
| `test_revision_input_change_requires_runtime_image_rebuild` | `WrapperTests` | a change to `network/revisions.py` alone changes the build inputs hash, so the runtime image is rebuilt |
| `test_audited_runs_mirror_relay_without_provider_settings_or_reserved_key` | `ProviderTests` | `audited` mode runs the mirror relay with no provider settings and no reserved key |
| `test_api_profile_receives_the_key_and_the_provider_settings` | `ProviderTests` | the API profile receives the key and the provider settings |
| `test_account_profile_never_receives_the_api_key` | `ProviderTests` | the account profile never receives the API key |

#### hull-cobalt

`tests/products/hull-cobalt/test_wrapper_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_help_documents_the_agent_variables_and_the_provider_hosts` | `WrapperTests` | help documents the agent variables and the provider hosts |
| `test_approval_bypass_keeps_session_hardening` | `WrapperTests` | the approval bypass leaves the session hardening unchanged |
| `test_yolo_values_and_shell_mode` | `WrapperTests` | the accepted `YOLO` values, and `--hull-shell` ignoring the switch |
| `test_unrestricted_sessions_use_the_image_entrypoint` | `WrapperTests` | an unrestricted session starts the image entry point |
| `test_fixed_settings_win_over_toolchain_and_forwarded_variables` | `WrapperTests` | fixed settings win over toolchain variables and forwarded variables |
| `test_unrestricted_api_key_only_by_explicit_name` | `WrapperTests` | an unrestricted session forwards an API key only when its name is listed |
| `test_unrestricted_godebug_is_only_forwarded_by_name` | `WrapperTests` | an unrestricted session forwards `GODEBUG` only by name |
| `test_revision_input_change_requires_runtime_image_rebuild` | `WrapperTests` | a change to `network/revisions.py` alone changes the build inputs hash, so the runtime image is rebuilt |
| `test_restricted_application_is_the_entrypoint` | `RestrictedTests` | a restricted session runs the agent entry program |
| `test_offline_forwards_no_api_key_by_default` | `RestrictedTests` | `offline` forwards no API key unless the forwarding list names it |
| `test_audited_disables_grease_ech_and_reserves_no_api_key` | `RestrictedTests` | `audited` mode disables GREASE and ECH and reserves no API key |
| `test_provider_api_key_per_profile` | `RestrictedTests` | `provider` mode forwards the API key per profile |
| `test_operator_profile_receives_no_api_key` | `RestrictedTests` | an operator profile receives no API key |
| `test_account_profile_never_receives_the_api_key` | `RestrictedTests` | the account profile never receives the API key |
| `test_restricted_shell_receives_no_agent_arguments` | `RestrictedTests` | a restricted `--hull-shell` receives no agent arguments |
| `test_qualification_probe_receives_no_agent_arguments` | `RestrictedTests` | the qualification probe receives no agent arguments |
| `test_restricted_sessions_pass_godebug_without_grease_ech` | `RestrictedTests` | restricted sessions pass `GODEBUG` without GREASE and ECH |
| `test_restricted_godebug_wins_over_toolchain_and_forwarding` | `RestrictedTests` | the restricted `GODEBUG` wins over toolchain and forwarded values |

#### hull-jade

`tests/products/hull-jade/test_wrapper_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_help_documents_the_bypass_and_the_provider_hosts` | `WrapperTests` | help documents the bypass and the provider hosts |
| `test_yolo_case_insensitive_and_no_socket` | `WrapperTests` | the `YOLO` switch is case-insensitive and no combination mounts a Podman socket |
| `test_permissions_and_hardening_independent_of_yolo` | `WrapperTests` | permissions and hardening do not depend on the switch; the leftover `PODMAN` opt-in is refused by the core |
| `test_unrestricted_codex_keeps_its_own_sandbox` | `WrapperTests` | an unrestricted session keeps the native sandbox of the agent |
| `test_unrestricted_api_key_only_by_explicit_name` | `WrapperTests` | an unrestricted session forwards an API key only when its name is listed |
| `test_shell_mode_receives_no_codex_arguments` | `WrapperTests` | `--hull-shell` receives no agent arguments |
| `test_revision_input_change_requires_runtime_image_rebuild` | `WrapperTests` | a change to `network/revisions.py` alone changes the build inputs hash, so the runtime image is rebuilt |
| `test_offline_protected_arguments_precede_the_bypass_and_user_arguments` | `RestrictedTests` | `offline` protected arguments come before the bypass and the user arguments |
| `test_provider_protected_arguments_and_api_key_per_profile` | `RestrictedTests` | `provider` protected arguments, and the API key per profile |
| `test_mirror_protected_arguments_without_provider_overrides` | `RestrictedTests` | `mirror` protected arguments without provider overrides |
| `test_audited_runs_with_mirror_relay_and_no_provider_overrides` | `RestrictedTests` | `audited` mode runs with the mirror relay and no provider overrides |
| `test_operator_profile_follows_its_authentication_method` | `RestrictedTests` | an operator profile follows its authentication method |
| `test_account_profile_never_receives_the_api_key` | `RestrictedTests` | the account profile never receives the API key |
| `test_restricted_shell_receives_no_codex_arguments` | `RestrictedTests` | a restricted `--hull-shell` receives no agent arguments |
| `test_qualification_probe_receives_no_codex_arguments` | `RestrictedTests` | the qualification probe receives no agent arguments |

#### hull-opal

`tests/products/hull-opal/test_wrapper_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_help_documents_provider_hosts_and_skills_opt_in` | `WrapperTests` | help documents the provider hosts and the skills opt-in |
| `test_help_has_no_engine_or_state_side_effects` | `WrapperTests` | help makes no engine call and creates no state |
| `test_arguments_are_forwarded_after_the_protected_prefix` | `WrapperTests` | arguments are forwarded after the protected `rovodev` prefix |
| `test_yolo_flag_is_added_only_for_bare_and_explicit_run_sessions` | `WrapperTests` | the managed `--yolo` flag is added only to a bare or an explicit `run` session |
| `test_explicit_run_is_consumed_and_arguments_keep_their_boundaries` | `WrapperTests` | an explicit `run` is consumed and the arguments keep their boundaries |
| `test_native_permission_flags_are_forwarded_without_the_managed_flag` | `WrapperTests` | native permission flags are forwarded without the managed flag |
| `test_other_native_commands_ignore_the_approval_preference` | `WrapperTests` | other native commands ignore the approval preference |
| `test_shell_mode_ignores_the_approval_preference` | `WrapperTests` | `--hull-shell` ignores the approval preference |
| `test_yolo_does_not_change_container_construction` | `WrapperTests` | the switch does not change how the container is built |
| `test_invalid_yolo_value_stops_before_the_engine` | `WrapperTests` | an invalid `YOLO` value stops before any engine call |
| `test_account_login_uses_rovodev_auth_login` | `WrapperTests` | account sign-in runs `rovodev auth login` |
| `test_shell_mode_never_adds_the_rovodev_prefix` | `WrapperTests` | `--hull-shell` never adds the `rovodev` prefix |
| `test_state_conflict_stops_before_the_engine` | `WrapperTests` | a state conflict stops before the engine |
| `test_shared_configuration_maps_the_discovered_acli_dir` | `WrapperTests` | shared configuration maps the discovered ACLI directory |
| `test_plugin_runtime_is_an_executable_project_guest_cache` | `WrapperTests` | the plugin runtime is an executable, per-project guest cache |
| `test_global_skills_require_exact_opt_in_and_are_read_only` | `WrapperTests` | global skills mount read-only on the exact opt-in only |
| `test_missing_global_skills_stops_before_the_engine` | `WrapperTests` | a missing global skills directory stops before the engine |
| `test_revision_input_change_requires_runtime_image_rebuild` | `WrapperTests` | a change to `network/revisions.py` alone changes the build inputs hash, so the runtime image is rebuilt |
| `test_audited_runs_acli_rovodev_behind_mirror_relay` | `ProviderTests` | `audited` mode runs `acli rovodev` behind the mirror relay |
| `test_account_profile_is_exact_and_carries_no_credentials` | `ProviderTests` | the account profile is exact and carries no credentials |
| `test_undeclared_destination_is_not_in_the_shipped_policy` | `ProviderTests` | an undeclared destination is absent from the shipped policy |
| `test_old_three_and_four_host_policies_are_rejected_when_selected` | `ProviderTests` | the old three- and four-host policies are rejected when selected |
| `test_provider_yolo_flag_follows_the_run_subcommand` | `ProviderTests` | in `provider` mode the `--yolo` flag follows the `run` subcommand |
| `test_provider_yolo_does_not_change_hardening_or_policy` | `ProviderTests` | in `provider` mode the switch changes neither hardening nor policy |

#### hull-quartz

`tests/products/hull-quartz/test_wrapper_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_help_documents_the_agent_variables_and_the_provider_hosts` | `WrapperTests` | help documents the agent variables and the provider hosts |
| `test_yolo_notice_only_for_enabled_values` | `WrapperTests` | the `YOLO` notice appears only for enabled values |
| `test_host_gitconfig_is_never_mounted` | `WrapperTests` | the host `.gitconfig` is never mounted, with or without the former opt-in |
| `test_npm_cache_is_no_longer_a_tmpfs` | `WrapperTests` | the npm cache is no longer a tmpfs; the guest scratch home holds it |
| `test_npm_cache_below_an_isolated_home_uses_the_guest_cache` | `WrapperTests` | below an isolated home the npm cache uses the guest cache |
| `test_global_skills_require_exact_opt_in_and_are_read_only` | `WrapperTests` | global skills mount read-only on the exact opt-in only |
| `test_missing_global_skills_stops_before_the_engine` | `WrapperTests` | a missing global skills directory stops before the engine |
| `test_pi_version_from_the_installation` | `WrapperTests` | the agent version comes from the installation, and former variables change nothing |
| `test_unrestricted_sessions_get_no_restricted_settings_or_unlisted_keys` | `WrapperTests` | an unrestricted session gets no restricted settings and no unlisted key |
| `test_revision_input_change_requires_runtime_image_rebuild` | `WrapperTests` | a change to `network/revisions.py` alone changes the build inputs hash, so the runtime image is rebuilt |
| `test_restricted_application_and_settings` | `RestrictedTests` | restricted application and settings |
| `test_restricted_settings_win_over_toolchain_and_forwarded_variables` | `RestrictedTests` | restricted settings win over toolchain and forwarded variables |
| `test_offline_forwards_no_provider_key` | `RestrictedTests` | `offline` forwards no provider key |
| `test_mirror_keeps_pi_settings_and_native_arguments` | `RestrictedTests` | `mirror` mode keeps the agent settings and the native arguments |
| `test_provider_mode_forwarding_and_provider_shorthand` | `RestrictedTests` | `provider` mode forwarding and the provider shorthand |
| `test_audited_forwards_provider_values_and_pi_settings` | `RestrictedTests` | `audited` mode forwards provider values with the agent settings |
| `test_restricted_shell_and_probe_receive_no_yolo_notice` | `RestrictedTests` | a restricted `--hull-shell` and the probe receive no `YOLO` notice |

#### hull-slate

`tests/products/hull-slate/test_wrapper_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_forwarded_env_matches_fixed_host_provider_sets` | `WindowsForwardingTests` | the variables forwarded through Windows match the fixed provider sets |
| `test_help_documents_the_agent_variables_and_the_provider_hosts` | `WrapperTests` | help documents the agent variables and the provider hosts |
| `test_fixed_xdg_bases_and_unrestricted_layout` | `WrapperTests` | fixed XDG bases and the unrestricted layout: host XDG variables do not relocate state and `.claude` is never mounted |
| `test_standalone_flag_injection_and_exclusions` | `WrapperTests` | the `--standalone` flag is injected, and the commands that exclude it |
| `test_provider_variable_sets_in_unrestricted_mode` | `WrapperTests` | provider variable sets in an unrestricted session, and an unsupported `PROVIDER` value |
| `test_native_variables_by_name` | `WrapperTests` | native variables forwarded by name |
| `test_isolated_state_keeps_the_guest_cache_and_scratch_directories` | `WrapperTests` | isolated state keeps the guest cache and scratch directories |
| `test_integrations_require_exact_opt_in` | `WrapperTests` | integrations mount only on the exact opt-in |
| `test_missing_integration_stops_before_engine` | `WrapperTests` | a missing opted-in integration stops before the engine |
| `test_yolo_sets_the_permission_outside_shell_mode` | `WrapperTests` | `YOLO` sets the permission outside `--hull-shell` |
| `test_unrestricted_credentials_only_by_name` | `WrapperTests` | an unrestricted session forwards credentials only by name |
| `test_revision_input_change_requires_runtime_image_rebuild` | `WrapperTests` | a change to `network/revisions.py` alone changes the build inputs hash, so the runtime image is rebuilt |
| `test_restricted_application_settings_and_native_variables` | `RestrictedTests` | restricted application settings and native variables |
| `test_restricted_switches_win_over_toolchain_and_forwarded_variables` | `RestrictedTests` | restricted switches win over toolchain and forwarded variables |
| `test_offline_forwards_no_provider_variable` | `RestrictedTests` | `offline` forwards no provider variable |
| `test_provider_credentials_via_env_vars_and_provider_selector` | `RestrictedTests` | provider credentials through `ENV_VARS` and the provider selector |
| `test_provider_selector_in_provider_mode_omits_openai_base_url` | `RestrictedTests` | the provider selector in `provider` mode omits `OPENAI_BASE_URL`, and an unknown provider is refused before the engine |
| `test_audited_forwards_provider_values_and_restricted_settings` | `RestrictedTests` | `audited` mode forwards provider values with the restricted settings |
| `test_restricted_shell_and_probe_get_no_bypass` | `RestrictedTests` | a restricted `--hull-shell` and the probe get no bypass |

#### hull-opal policy

`tests/products/hull-opal/test_policy_agent.py`

| Test | Class | Covers |
| --- | --- | --- |
| `test_shipped_policy_is_exact_and_accepted` | `RovoPolicyTests` | the shipped policy is exact and accepted |
| `test_undeclared_destination_requires_a_separate_profile` | `RovoPolicyTests` | an undeclared destination needs a separate profile |
| `test_undeclared_host_replacing_a_required_host_is_rejected` | `RovoPolicyTests` | an undeclared host replacing a required host is rejected |
| `test_different_port_is_rejected` | `RovoPolicyTests` | a different port is rejected |
| `test_old_three_host_policy_is_rejected` | `RovoPolicyTests` | the old three-host policy is rejected |
| `test_old_four_host_policy_is_rejected` | `RovoPolicyTests` | the old four-host policy, without the plugin download host, is rejected |
| `test_wildcard_or_ip_destination_is_rejected` | `RovoPolicyTests` | a wildcard or IP destination is rejected |
| `test_no_unrestricted_fallback_profile` | `RovoPolicyTests` | no profile falls back to unrestricted networking |

### Setup cases

The `test_setup_wrapper_agent.py` file of each product: the guided setup run through the product's own launcher. The shared base is `tests/test_setup_wrapper.py`.

| Test | Class | Products | Covers |
| --- | --- | --- | --- |
| `test_setup_entry_rejects_pipes_and_mixed_arguments_but_help_is_independent` | `SetupWrapperTests` | ACOPRX | the setup entry refuses piped input and mixed arguments, while help stays independent |
| `test_missing_mode_keeps_help_setup_and_fixed_qualification_dispatch` | `SetupWrapperTests` | ACOPRX | help, setup and fixed qualification keep their dispatch when no mode is set |
| `test_basic_questionnaire_uses_claude_defaults_without_acknowledgement` | `SetupWrapperTests` | C | the basic questionnaire uses the product defaults and asks for no acknowledgement |
| `test_podman_setup_recovers_api_preferences_and_uses_host_ca_choice` | `SetupWrapperTests` | CRX | setup against a Podman engine recovers the saved API preferences and applies the host CA choice |
| `test_pty_questionnaire_before_invalid_provider_runtime_and_missing_image` | `SetupWrapperTests` | ACOPRX | the terminal questionnaire runs before an invalid provider runtime or a missing image is reported |
| `test_setup_plan_names_unenforced_budgets_without_a_question` | `SetupWrapperTests` | ACOPRX | the setup plan names budgets the engine cannot enforce, without a question |
| `test_setup_without_a_launch_service_offers_only_unrestricted_networking` | `SetupWrapperTests` | ACOPRX | without a launch service setup offers only unrestricted networking |
| `test_questionnaire_cancellation_has_no_mutation` | `SetupWrapperTests` | ACOPRX | cancelling the questionnaire changes nothing |
| `test_managed_real_wrapper_admits_saved_modes_and_preserves_network_overrides` | `SetupWrapperTests` | ACOPRX | the managed launcher admits the saved modes and keeps explicit network overrides |
| `test_managed_help_bypasses_corrupt_json_python_and_podman` | `SetupWrapperTests` | ACOPRX | managed help ignores corrupt JSON and needs neither Python nor Podman |
| `test_managed_rerun_reviews_saved_defaults_without_inheriting_launch_values` | `SetupWrapperTests` | ACOPRX | a managed rerun reviews the saved defaults and does not inherit launch-time values |
| `test_basic_pty_never_acknowledges_provider_after_failed_refresh` | `SetupWrapperTests` | APX | the basic terminal questionnaire never acknowledges the provider after a failed refresh |
| `test_basic_requires_a_verified_service_without_asking_or_mutating` | `SetupWrapperTests` | APX | basic setup needs a verified launch service and neither asks nor changes anything without one |
| `test_basic_rerun_keeps_saved_gemini_method` | `SetupWrapperTests` | A | a basic rerun keeps the saved authentication method |
| `test_podman_machine_basic_setup_restores_gemini_preferences_and_keeps_them_on_failed_smoke` | `SetupWrapperTests` | A | basic setup on a Podman machine restores the saved preferences and keeps them after a failed smoke check |
| `test_basic_account_sign_in_is_named_without_a_prompt` | `SetupWrapperTests` | A | basic setup names the account sign-in without prompting |
| `test_mirror_questionnaire_requires_acknowledgement_and_skips_authentication` | `SetupWrapperTests` | AP | the mirror questionnaire requires the acknowledgement and skips authentication |
| `test_basic_questionnaire_uses_rovo_defaults_without_acknowledgement` | `SetupWrapperTests` | R | the basic questionnaire uses the product defaults and asks for no acknowledgement |
| `test_advanced_questionnaire_saves_the_chosen_approval_preference` | `SetupWrapperTests` | R | the advanced questionnaire saves the chosen approval preference |
| `test_saved_preference_loads_and_caller_environment_takes_precedence` | `SetupWrapperTests` | R | a saved preference loads, and the caller environment takes precedence |
| `test_basic_rerun_keeps_saved_pi_method` | `SetupWrapperTests` | P | a basic rerun keeps the saved authentication method |
| `test_saved_legacy_method_migrates_to_pi_on_setup_rerun` | `SetupWrapperTests` | P | a saved legacy method migrates on a setup rerun |
| `test_podman_machine_basic_setup_restores_pi_preferences_and_keeps_them_on_failed_smoke` | `SetupWrapperTests` | P | basic setup on a Podman machine restores the saved preferences and keeps them after a failed smoke check |
| `test_basic_selects_single_pi_profile_without_provider_prompt` | `SetupWrapperTests` | P | basic setup selects the single profile without a provider prompt |
| `test_podman_machine_basic_setup_restores_opencode_preferences_and_keeps_them_on_failed_smoke` | `SetupWrapperTests` | O | basic setup on a Podman machine restores the saved preferences and keeps them after a failed smoke check |
| `test_basic_setup_selects_unified_opencode_profile_without_provider_question` | `SetupWrapperTests` | O | basic setup selects the unified profile without a provider question |

### Setup runtime cases

The `test_setup_runtime_agent.py` file of each product: opt-in checks of a real rootless installation (`--setup-runtime`).

| Test | Class | Products | Covers |
| --- | --- | --- | --- |
| `test_fresh_provider_new_terminal_rerun_offline_and_failed_update` | `SetupRuntime` | ACOPRX | fresh `provider` setup, a new terminal, an `offline` rerun and a failed update (opt-in real rootless setup) |
| `test_unrestricted_fresh_setup_and_shell` | `SetupRuntime` | ACOPRX | fresh unrestricted setup and `--hull-shell` (opt-in real rootless setup) |
| `test_shared_state_choice_launches_with_host_gemini` | `SetupRuntime` | A | the shared-state choice launches with the host agent configuration |
| `test_provider_gemini_transcript` | `SetupRuntime` | A | a `provider` setup transcript |
| `test_provider_account_sign_in_declined_and_accepted` | `SetupRuntime` | A | account sign-in declined and accepted |
| `test_wrapper_built_runtime_passes_the_staleness_check` | `SetupRuntime` | P | the runtime the launcher built passes the staleness check |
| `test_mirror_setup_and_new_terminal_launch` | `SetupRuntime` | P | `mirror` setup and a launch from a new terminal |
| `test_provider_pi_transcript` | `SetupRuntime` | P | a `provider` setup transcript |

### Image pin cases

The `test_image_pins_agent.py` file of each product: its recipe, its pinned CLI version and its downloads. The shared base is `tests/test_image_pins.py`.

| Test | Class | Products | Covers |
| --- | --- | --- | --- |
| `test_shipped_recipe_is_pinned_and_matches_policy` | `ImagePinTests` | CORX | the shipped recipe is pinned and matches the policy |
| `test_mutated_recipes_are_rejected` | `ImagePinTests` | ACOPX | mutated recipes are rejected |
| `test_cli_install_trusts_the_optional_build_ca` | `ImagePinTests` | C | the CLI install trusts the optional build CA |
| `test_shipped_recipe_is_pinned` | `ImagePinTests` | AP | the shipped recipe is pinned |
| `test_agy_version_matches_the_tested_policy_version` | `ImagePinTests` | A | the pinned version matches the tested policy version |
| `test_artifact_download_honors_the_optional_host_ca` | `ImagePinTests` | AO | the artifact download honors the optional host CA |
| `test_build_context_admits_only_the_relay_inputs` | `ImagePinTests` | X | the build context admits only the relay inputs |
| `test_floating_and_drifted_inputs_are_rejected` | `ImagePinTests` | R | floating and drifted inputs are rejected |
| `test_acli_download_trusts_the_optional_build_ca` | `DownloadCaTests` | R | the ACLI download trusts the optional build CA |
| `test_version_matches_policy_tested_cli` | `ImagePinTests` | P | the pinned version matches the tested policy version |
| `test_nanorc_directive_message_names_the_line` | `ImagePinTests` | P | a rejected `nanorc` directive names its line |
| `test_workdir_needs_no_engine_creation` | `ImagePinTests` | P | the `WORKDIR` check needs no engine-created directory |

## Other shared test files

These shared files change with the core; they are not product tests and are not counted above.

| File | Change |
| --- | --- |
| `tests/test_alignment.py` | checks `agent/launcher.sh` and the thin entry script instead of profile values inside the product tree; compares `agent/launcher.sh` with `agent/profile.json` and `AGENT_CREDENTIALS` with `agent/policies/default.json` |
| `tests/test_agent_profile.py` | `native.exec`, `native.exec_tmp`; `install.runtime_build` removed |
| `tests/test_setup.py` | setup builds through the product tree only (`runtime_build` removed); setup and smoke drop `ENV_VARS` and `READONLY_STATE` |
| `tests/test_qualification.py` | a missing mode resolves to the profile default |

### Shared test modules

Every `tests/test_*.py` module, with what it covers. The launcher, wrapper and network runtime
modules are mapped case by case in the tables of this document.

| Module | Covers |
| --- | --- |
| `tests/test_acl.py` | project egress ACL rules and the host ACL store |
| `tests/test_agent_profile.py` | the agent profile loader: closed schema, derived names and protected paths |
| `tests/test_alignment.py` | the guard rails of the shared components: the literal scan, the thin entries, profile and launcher consistency, LF line endings |
| `tests/test_areas.py` | the map of source areas `tools/test-areas.json`, its library and the selector |
| `tests/test_assemble.py` | `tools/assemble.py` and the synthetic product fixtures |
| `tests/test_cache.py` | the `--hull-cache` guest storage command |
| `tests/test_dependency_mirror.py` | the dependency mirror HTTP boundary against controlled upstreams |
| `tests/test_engine.py` | the session container engine: shared build inputs and recipe |
| `tests/test_guard.py` | the native guard components; the `guard` runner mode runs them, and mocked passes are never enforcement evidence |
| `tests/test_image_pins.py` | credential-free checks that the image inputs are pinned |
| `tests/test_kit_packaging.py` | the toolchain kit packager and its smoke record check |
| `tests/test_launcher.py` | the shared launcher core through the thin entry: mapped in the tables above |
| `tests/test_legacy_names.py` | `tools/legacy-names.py` |
| `tests/test_local.py` | the global local endpoint store, the `--hull-local` command and its banner |
| `tests/test_local_endpoints.py` | local endpoint validation: grammar, address class and snapshots |
| `tests/test_local_forward.py` | the trusted plain-HTTP forward path: validation, framing, streaming and records |
| `tests/test_macos_launcher.py` | the macOS transport and the protected guest handoff, simulated on Linux |
| `tests/test_mirror_profiles.py` | mirror profile parsing and the host library operations |
| `tests/test_mirror_validate.py` | `tools/mirror-validate.sh` and `tools/mirror-validate.ps1` |
| `tests/test_mux.py` | the multiplex protocol: bounded transport, state machine and cross-stream isolation (the `mux` runner mode) |
| `tests/test_netlog.py` | session traffic log retention and the `--hull-netlog` command |
| `tests/test_network_feasibility.py` | the opt-in rootless Unix-socket egress topology gate |
| `tests/test_network_policy.py` | negative tests of the trusted network boundary |
| `tests/test_network_runtime.py` | opt-in network acceptance with synthetic state: mapped in "Network runtime cases" |
| `tests/test_network_tls_fixture.py` | the API shape table of the synthetic TLS fixture |
| `tests/test_parallel_tests.py` | `tools/parallel_tests.py` |
| `tests/test_parity.py` | `tools/parity.py`, the family workspace block check |
| `tests/test_platform.py` | eligibility by capability and stable release, never a distribution matrix |
| `tests/test_powershell_tool.py` | `tools/powershell.sh` and the analyzer pin |
| `tests/test_privacy.py` | the standalone publication privacy checker |
| `tests/test_product_packaging.py` | packaging assembled products with `--product` |
| `tests/test_product_tests.py` | `tools/product-tests.py`: product trees, selection and runner modes |
| `tests/test_products.py` | static checks of the eight product definitions |
| `tests/test_qualification.py` | qualification contracts and credential-free installed-path acceptance |
| `tests/test_release_packaging.py` | deterministic GitHub release packaging |
| `tests/test_release_run.py` | `tools/release-run.sh` with stub tools |
| `tests/test_render_docs.py` | `docs/templates/` and `tools/render_docs.py` |
| `tests/test_runtime.py` | opt-in runtime cases of `hull-core`: mapped in "Runtime cases" |
| `tests/test_session.py` | the restricted-session helper contracts with a synthetic engine |
| `tests/test_setup.py` | synthetic setup tests with fake engines and no credentials |
| `tests/test_setup_runtime.py` | opt-in real rootless setup acceptance of `hull-core` (`setup-runtime`) |
| `tests/test_setup_wrapper.py` | setup checks through `hull-core`'s own wrapper and profile |
| `tests/test_smoke_candidate.py` | `tools/smoke-candidate.sh` against stub archives |
| `tests/test_spike_rovo_dev.py` | the portable Rovo Dev spike tool |
| `tests/test_tls_client_hello.py` | ClientHello identity, framing and adversarial length regressions |
| `tests/test_tls_proxy.py` | production proxy and relay inspection with controlled upstream byte counters |
| `tests/test_toolchains.py` | the toolchain library with native disposable storage and a fake engine |
| `tests/test_update_check.py` | `tools/update-check.py` with local Git workspaces and synthetic answers |
| `tests/test_verify_published_release.py` | `tools/verify-published-release.py` with a fake `gh` |
| `tests/test_windows_bootstrap.py` | `launcher/windows/bootstrap.sh` |
| `tests/test_windows_enter.py` | `launcher/windows/enter.sh` |
| `tests/test_wrapper.py` | the launcher through `hull-core`'s own wrapper and profile: mapped in the tables above |

### Shared support modules

The helper and fixture modules under `tests/` that hold no `test_*` module of their own.

| Module | Provides |
| --- | --- |
| `tests/common_runtime_cases.py` | the runtime cases every product runs (`CommonRuntimeTests`) |
| `tests/engine_runtime_cases.py` | the session container engine runtime cases every product runs (`SessionEngineTests`) |
| `tests/fake_podman.py` | the shared fake Podman engine of the launcher tests |
| `tests/wrapper_harness.py` | the fake-Podman launch harness of the product end-to-end tests |
| `tests/sandbox_profile.py` | the shared test view of the agent profiles; shared tests use no agent literal |
| `tests/network_fixture.py` | the credential-free topology fixture; never a production egress proxy |
| `tests/network_tls_fixture.py` | the test image entry point: a controlled TLS endpoint beside the production proxy |
| `tests/tls_binding_fixture.py` | the controlled acceptance run inside the production guard and confined relay |
| `tests/proxy_budget_fixture.py` | the maximum-stream fixture, run behind the real guard |
| `tests/guard_runtime_fixture.py` | credential-free assertions run behind the production guard |
| `tests/guard_bind_fixture.py` | the guarded half of the Unix-socket bind control |
| `tests/guard_mux_fixture.py` | the synthetic application the confined production relay runs |
| `tests/guard_terminal_probe.py` | whether a terminal can attach to a `--read-only` container through the runner's Podman client |
| `tests/idle_mux_fixture.py` | the opt-in idle acceptance fixture |
| `tests/mux_failure_fixture.py` | TLS traffic across test-owned wire faults and production code |
| `tests/mux_fault_boundary.py` | test-owned wire faults outside unmodified guard, relay and proxy processes |
| `tests/mirror_rpm_runtime.py` | real DNF clients through the production relay and trusted mirror code |

## Windows Podman machine support

Shared cases added for Windows support, with the requirement each one covers.

| File | Case | Requirement |
| --- | --- | --- |
| `tests/test_alignment.py` | `test_repository_text_files_have_no_carriage_return`, `test_carriage_return_is_detected` | Scripts keep LF line endings in every repository |
| `tests/test_setup.py` | `test_crlf_installation_input_is_refused_before_a_release_exists` | Installation inputs with carriage returns are refused |
| `tests/test_launcher.py` | `test_windows_system_and_profile_folders_refused_before_engine` | Sensitive workspace roots are refused (Windows folders) |
| `tests/test_setup.py` | `test_launch_service_checks_endpoints_then_the_user_manager`, `test_user_manager_needs_a_working_systemctl_user_session` | Setup without a launch service offers only unrestricted networking (probe) |
| `tests/test_setup.py` | `test_restricted_mode_proposes_a_service_endpoint_over_a_saved_local_engine` | Restricted modes propose a service endpoint |
| `tests/test_launcher.py` | `test_setup_guidance_from_the_windows_entry_names_the_windows_step`, `test_provider_setup_guidance_from_the_windows_entry` | Network modes from setup, without delegation (restricted mode without a prepared installation: the guidance names `<name>.ps1 --hull-setup` from Windows) |
| `tests/test_guard.py` (`--guard`) | `test_terminal_interrupt_reaches_an_application_without_a_handler`, `test_terminal_interrupt_is_delivered_once`, `test_term_sent_to_the_container_reaches_the_application`, `test_exit_status_does_not_wait_for_background_processes`, `test_waiting_guard_is_confined_and_keeps_only_standard_error`, `test_real_provider_preconnect_and_descriptor_contract` (the guard holds no FD 3). The last two assert that the application cannot list the non-dumpable guard's descriptors or open its memory, and read those descriptors through an observer outside the guard's confinement (`podman exec --privileged --user 0`) | Restricted sessions run the application under a confined init (`network-egress`) |
| `tests/test_guard.py` (`--guard`) | `test_relay_is_non_dumpable_and_not_a_child_of_the_application` checks that the guard is the relay worker's parent, the application cannot list the worker's descriptors or open its memory, and only the worker holds the data channel | Trusted bootstrap and descriptor hygiene (`network-egress`) |
| `tests/test_setup.py` | `test_without_a_launch_service_only_unrestricted_networking_is_offered`, `test_declined_unrestricted_networking_without_a_service_changes_nothing`, `test_saved_offline_mode_without_a_service_needs_explicit_confirmation` | Setup without a launch service offers only unrestricted networking (questionnaire) |
| `tests/test_setup_wrapper.py` | `test_setup_without_a_launch_service_offers_only_unrestricted_networking` | Setup without a launch service offers only unrestricted networking (real product tree) |
| `tests/test_setup.py`, `tests/test_launcher.py` | `test_local_endpoint_leaves_container_host_unset`, `test_empty_engine_context_reaches_podman_unset` | Setup without a launch service offers only unrestricted networking (local endpoint leaves `CONTAINER_HOST` unset) |
| `tests/test_setup.py` | `test_writable_mounts_must_not_reach_the_windows_entry`, `test_windows_entry_comparison_ignores_case_only_on_drive_mounts`, `test_managed_launch_names_the_overlapping_windows_entry` | Entry directory stays outside writable mounts |
| `tests/test_windows_bootstrap.py` | `test_arguments_reach_the_managed_command_unchanged`, `test_no_arguments_and_one_empty_argument_differ`, `test_malformed_argument_transport_is_refused` | Arguments reach the session unchanged (distribution side) |
| `tests/test_windows_bootstrap.py` | `test_windows_paths_are_translated_or_refused_with_specific_messages`, `test_relative_invocation_from_the_home_directory` | Windows working directory translation |
| `tests/test_windows_bootstrap.py` | `test_missing_transport_or_installation_parts_stop_before_the_command` | Installation location and missing installation |
| `tests/test_windows_bootstrap.py` | `test_distribution_started_without_the_machine_stops_before_the_command` | Machine started by Podman (distribution started by WSL alone) |
| `tests/test_windows_bootstrap.py` | `test_saved_delegation_stops_before_the_command`, `test_saved_network_modes_run_the_command` | Saved delegation refused |
| `tests/test_windows_bootstrap.py` | `test_arguments_reach_the_managed_command_unchanged` (through the release's helper, with `XDG_RUNTIME_DIR=/run/user/<uid>`) | Sessions and setup in the machine's systemd namespaces (bootstrap) |
| `tests/test_windows_enter.py` | `test_command_runs_in_systemd_namespaces_with_environment_and_status`, `test_standard_streams_pass_through`, `test_direct_run_when_pid_1_is_systemd`, `test_lowest_root_systemd_of_a_child_namespace_is_the_target`, `test_missing_systemd_stops_before_sudo`, `test_password_required_stops_before_entering`, `test_transport_of_a_failed_start_is_removed_by_the_next_start`, `test_inner_part_accepts_only_its_own_transport_file`, `test_usage` | Sessions and setup in the machine's systemd namespaces (namespace helper) |
| `tests/test_setup.py` | `test_windows_entry_marker_replaces_linux_guidance` | Setup started by the Windows entry |
| `tests/test_setup.py` | `test_candidate_tags_are_recorded`, `test_abandoned_candidate_tags_are_removed_and_others_kept`, `test_main_removes_only_the_tags_of_a_candidate_it_did_not_activate` | Repeatable setup with owned recovery (abandoned candidate tags) |
| `tests/test_setup.py` | `test_manifest_mode_prints_the_installation_inputs` | Self-contained installed copy (payload list from setup's manifest) |
| `tests/test_setup.py` | `test_unreadable_socket_candidate_is_not_a_service`, `test_saved_delegation_is_migrated_by_setup_with_a_notice` | Setup without a launch service offers only unrestricted networking (probe errors); saved delegation migrated |
| `tests/test_setup.py` | `test_manifest_copies_complete_native_inputs_without_credentials` (bootstrap and namespace helper in the release) | Ordinary launches run the managed installation in the machine distribution |
| `tests/test_alignment.py` | `test_powershell_entry_is_the_fixed_thin_entry`, `test_powershell_files_are_ascii`, `test_scan_detects_an_injected_identifier` (shim, bootstrap, namespace helper, shim tests) | Thin PowerShell entry script; Shared Windows shim and bootstrap; Supported PowerShell versions |
| `tests/windows/shim_tests.ps1` | 78 cases, each named after its `windows-launcher` or `windows-installation` requirement and scenario: launches and selection, missing distribution, user and installation, stopped machine and a distribution started by WSL alone, arguments and their limit, forwarded, reserved, invalid and empty variables, the key variables of the authentication methods (forwarded when set, named in the help, none for a profile without methods), a Windows configuration path, restoration, location, modes, pipeline input and 5.1 redirected input, exit status, help, setup routing through the namespace helper and a checkout without it, the CRLF refusal, the user `PATH` strings, and install, update, interrupted and concurrent installs, install checks and uninstall | `windows-launcher` scenarios that need no Windows host |

## Session container engine

Shared and per-product cases of the `session-container-engine` capability and of
the leftover delegation refusal (change `replace-podman-delegation-with-session-engine`).
The session engine runtime cases live once in the shared module
`tests/engine_runtime_cases.py`; each product's `tests/test_runtime.py` imports
`SessionEngineTests` from it (change `share-runtime-cases`).

| File | Cases | Requirement |
| --- | --- | --- |
| `tests/test_launcher.py` | `test_session_engine_owns_the_network_and_joins_the_session` | Engine in every session; Loopback endpoint; Engine mounts only the workspace and the image store; Engine lifecycle follows the session; the private `/etc/hosts` (design D1) |
| `tests/test_launcher.py` | `test_engine_without_images_and_without_the_library`, `test_engine_can_be_disabled_for_one_launch`, `test_old_format_store_gives_an_engine_without_the_store` | Engine in every session (no images, mount disabled, engine disabled, old-format store); Engine mounts only the workspace and the image store (engine without the library); Engine errors name the opt-out (restricted session without an engine) |
| `tests/test_launcher.py` | `test_session_without_an_engine_leaves_the_store_alone` | Empty image store at launch (unsafe store path, session without an engine) |
| `tests/test_launcher.py` | `test_engine_failures_stop_the_launch_before_the_session`, `test_engine_readiness_is_polled_every_quarter_second`, `test_signal_removes_the_engine_with_the_session`, `test_engines_of_launchers_that_no_longer_run_are_removed` | Engine lifecycle follows the session; Session-owned engine storage; Engine errors name the opt-out; the readiness polling (design D6 of `always-start-session-engine`) |
| `tests/test_launcher.py` | `test_engine_budgets_follow_the_agent_rules` | Engine budgets |
| `tests/test_launcher.py` | `test_leftover_delegation_opt_in_is_refused` | Leftover delegation opt-in is refused |
| `tests/test_engine.py` | `test_recipe_is_pinned_offline_and_replaces_base_defaults`, `test_configuration_keeps_private_namespaces`, `test_options_hold_exactly_the_documented_exceptions`, `test_mounts_are_storage_store_workspace_and_ca_only`, `test_options_without_a_store` | Fixed engine hardening exceptions; Engine carries no secrets; Engine mounts only the workspace and the image store |
| `tests/test_engine.py` | `EngineStoreTests` | Empty image store at launch (the store skeleton, design D3 of `always-start-session-engine`) |
| `tests/test_qualification.py` | `test_engine_launch_requires_a_qualified_engine` | Engine containment is qualified; Engine errors name the opt-out (qualification without engine checks) |
| `tests/test_toolchains.py` | `test_image_recipe_validation`, `test_image_recipe_pulls_into_the_store_through_an_engine_helper`, `test_local_image_is_copied_by_id_and_checked`, `test_shared_image_stays_until_its_last_toolchain_is_removed`, `test_image_removal_waits_for_idle_engines`, `test_engines_without_the_store_do_not_block_removal`, `test_image_check_runs_against_a_temporary_engine_without_network`, `test_images_are_listed_for_the_agent_and_reported_to_the_launcher` | toolchain-library image requirements |
| `tests/test_toolchains.py` | `test_launch_env_initializes_the_image_store`, `test_launch_env_without_an_engine_leaves_the_store_alone` | Empty image store at launch |
| `tests/engine_runtime_cases.py` (`run-runtime.sh`; imported by each product's `tests/test_runtime.py`) | `SessionEngineTests` | Engine in every session (no images, mount disabled, engine disabled, first image added during a session); Empty image store at launch (new library); Library images run offline from a read-only store; Nested containers have private process and host-name views; Two sessions; Image added during a session; Prompt cleanup of finished exec sessions; Nested containers have no default task limit |
| `tests/test_network_runtime.py` (`--network`) | `test_offline_session_engine_has_no_external_path` | Engine shares the session network boundary |

The product tree copies of `SessionEngineTests` compared with the reference at the
change base (`67efe78`) differed as follows; design D4 resolved each
difference and the shared module carries the folded-in behavior:

- **Folded in:**
  - the `test ! -S /run/podman/podman.sock` session assertion in
    `test_session_engine_runs_library_images_inside_the_session_boundaries`
    (`hull-cobalt`, `hull-quartz`, `hull-slate`; shared `container-isolation`);
  - graceful `terminate`/`wait`/`kill`/`communicate` cleanup helpers and the
    `select` readiness wait in the concurrent and cgroup delegation cases
    (`hull-cobalt`, `hull-quartz`, `hull-slate`);
  - `bash <entry>` invocation, which does not depend on the entry mode bit
    (`hull-quartz`, and the module for every entry call);
  - `env=self.env` on the `podman ps` engine listing and the cgroup
    `podman exec` listing (`hull-quartz`);
  - resolved temporary base and native paths (`hull-quartz`, `hull-slate`);
  - the workspace root from `HULL_TEST_STATE_ROOT` with a
    `REAL_ROOT / '.test-state'` fallback and `parents=True, exist_ok=True`,
    removing the writable-checkout assumption (`hull-cobalt`, `hull-jade`,
    `hull-quartz`, `hull-slate`) without the agent-named root variables;
  - forwarding `XDG_RUNTIME_DIR` beside `CONTAINER_HOST` when set
    (`hull-quartz`, and design D3 for every product).
- **Dropped:**
  - the agent-named root variables `CODEX_TEST_ROOT` (`hull-jade`) and
    `PI_TEST_ROOT` (`hull-quartz`);
  - naming the project from `self.base.name` instead of `project-<token>`
    (`hull-cobalt`, `hull-quartz`, `hull-slate`);
  - older skip-message text and comment-only wording differences
    (`hull-cobalt`, `hull-jade`, `hull-quartz`, `hull-slate`);
  - the older `add_image()` signature without `image_id`
    (`hull-amber`, `hull-cobalt`, `hull-jade`);
  - the systemd case's skip-unless-override harness and direct
    `SYSTEMD_SAMPLE` reference (`hull-quartz`, `hull-slate`), replaced by the
    shared `systemd_sample()` recipe builder;
  - the cgroup delegation case's older text without the
    `NESTED_DEFAULT_PIDS` probe and `align-nested-task-limit` assertion
    (`hull-quartz`, `hull-slate`);
  - the agent-tied `start_crowd` name prefixes (`claude-`, `antigravity-`,
    `codex-`, `pi-`, `opencode-`), replaced by the neutral
    `hull-test-crowd-` name;
  - the missing cases supplied by the shared class (six in `hull-amber`,
    `hull-cobalt` and `hull-jade`; four in `hull-quartz` and `hull-slate`;
    all ten in `hull-opal`).

## Network runtime cases

Every case of the five agent products' `tests/test_network_runtime.py` before
the monorepo cutover, and where it is covered now. "reference" names the case
of the reference's `tests/test_network_runtime.py` that runs the same behavior
with the fixture profile: provider sessions through the fixture agent's own
launcher and gate, offline sessions through the reference product. Every
agent-specific case runs from `tests/products/<name>/test_network_runtime_agent.py`;
the shared and reference cases remain in the generic
`tests/test_network_runtime.py`. This table maps each product case to its
shared or reference case or to its product test file.

| Case | Products | Covered by |
| --- | --- | --- |
| `test_actual_agy_tool_with_synthetic_gemini_api` | A | `tests/products/hull-cobalt/test_network_runtime_agent.py`: the agent CLI against a synthetic provider API |
| `test_actual_claude_bash_tool_with_synthetic_messages_api` | C | `tests/products/hull-amber/test_network_runtime_agent.py`: the agent CLI against a synthetic provider API |
| `test_actual_codex_shell_tool_with_synthetic_responses_api` | X | `tests/products/hull-jade/test_network_runtime_agent.py`: the agent CLI against a synthetic provider API |
| `test_actual_opencode_shell_tool_with_synthetic_chat_api` | O | `tests/products/hull-slate/test_network_runtime_agent.py`: the agent CLI against a synthetic provider API |
| `test_actual_pi_bash_tool_with_synthetic_chat_api` | P | `tests/products/hull-quartz/test_network_runtime_agent.py`: the agent CLI against a synthetic provider API |
| `test_agent_budgets_are_effective_and_lifetime_cleans_owned_proxy` | CXAOP | reference: `test_agent_budgets_are_effective_and_lifetime_is_enforced` |
| `test_agy_tui_starts_and_quits_under_the_guard` | A | `tests/products/hull-cobalt/test_network_runtime_agent.py`: the agent TUI under the guard |
| `test_bootstrap_failure_after_proxy_setup_cleans_owned_resources` | CXAOP | reference: `test_bootstrap_failure_after_proxy_setup_cleans_owned_resources` |
| `test_cli_credentials_and_optional_controls_both_state_modes` | AP | `tests/products/hull-cobalt/test_network_runtime_agent.py` and `tests/products/hull-quartz/test_network_runtime_agent.py`: the agent CLI's credentials and optional controls |
| `test_cli_credentials_permission_and_optional_controls_both_state_modes` | O | `tests/products/hull-slate/test_network_runtime_agent.py`: the agent CLI's credentials and optional controls |
| `test_cli_permission_modes_and_optional_controls_both_state_modes` | C | `tests/products/hull-amber/test_network_runtime_agent.py`: the agent CLI's permission modes and optional controls |
| `test_cli_permission_modes_api_key_and_optional_controls_both_state_modes` | X | `tests/products/hull-jade/test_network_runtime_agent.py`: the agent CLI's permission modes and optional controls |
| `test_checkout_installation_holds_every_qualified_file` | CXAOP | `tests/products/<name>/test_network_runtime_agent.py`: each agent product's installation list; reference: `test_checkout_installation_holds_every_qualified_file` |
| `test_codex_native_sandbox_fails_closed_under_the_guard` | X | `tests/products/hull-jade/test_network_runtime_agent.py`: the agent's native sandbox under the guard |
| `test_concurrent_policies_and_signal_cleanup_are_owned` | CXAOP | reference: `test_concurrent_policies_and_signal_cleanup_are_owned` |
| `test_documentation_mcp_host_only_with_account_and_api_docs` | X | `tests/products/hull-jade/test_network_runtime_agent.py`: the agent's real policy profiles and hosts |
| `test_documented_toolchain_examples_in_an_offline_session` | C | obsolete since `remove-bundled-catalogs`: the bundled toolchain catalog it adds by name was removed |
| `test_guarded_arguments_stdin_status_and_tty_both_state_modes` | CXAOP | the shared case explicitly selects guarded `--hull-shell` mode in every product; product-specific cases exercise the agent's native entry program |
| `test_image_recipe_check_runs_without_network` | CXAOP | reference: `test_image_recipe_check_runs_without_network` |
| `test_interrupted_and_failed_creation_recovers_both_roles` | CXAOP | reference: `test_interrupted_and_failed_creation_recovers_both_roles` |
| `test_leftover_delegation_opt_in_and_other_values` | CXAOP | reference: the case of the same name covers offline mode; and `tests/products/<name>/test_network_runtime_agent.py` for C, A, O, P and X: the product copy runs the same refusal with the agent's own provider settings and approval variable; the refusal precedes every mode check (`test_leftover_delegation_opt_in_is_refused`) |
| `test_offline_defaults_and_leftover_delegation_refusal` | CXAOP | reference: `test_offline_defaults_and_leftover_delegation_refusal` |
| `test_offline_session_engine_has_no_external_path` | CXAOP | reference: `test_offline_session_engine_has_no_external_path` |
| `test_opentui_starts_and_quits_under_the_guard` | O | `tests/products/hull-slate/test_network_runtime_agent.py`: the agent TUI under the guard |
| `test_pi_tui_starts_and_quits_under_the_guard` | P | `tests/products/hull-quartz/test_network_runtime_agent.py`: the agent TUI under the guard |
| `test_provider_uses_real_proxy_and_cleans_resources` | CXAOP | reference: `test_provider_uses_real_proxy_and_cleans_resources`; and `tests/products/<name>/test_network_runtime_agent.py` for C, A and X: the product copy runs the agent's own provider session and spares an unrelated container with the same role label |
| `test_proxy_budgets_at_maximum_streams_and_slow_inspection` | CXAOP | reference: `test_proxy_budgets_at_maximum_streams_and_slow_inspection` |
| `test_proxy_death_fails_closed_and_preserves_status` | CXAOP | reference: `test_proxy_death_fails_closed_and_preserves_status` |
| `test_proxy_resource_exhaustion_is_bounded_and_fails_closed` | CXAOP | reference: `test_proxy_resource_exhaustion_is_bounded_and_fails_closed` |
| `test_proxy_starts_beside_containers_holding_more_than_its_budget` | CXAOP | reference: `test_proxy_starts_beside_containers_holding_more_than_its_budget` |
| `test_readiness_binds_policy_guard_and_protocol` | CXAOP | reference: `test_readiness_binds_policy_guard_and_protocol` |
| `test_provider_mode_without_prepared_policy_stops_before_application` | R | `tests/products/hull-opal/test_network_runtime_agent.py`: the Rovo Dev provider setup check |
| `test_undeclared_destination_has_no_unrestricted_fallback` | R | `tests/products/hull-opal/test_network_runtime_agent.py`: Rovo Dev restricted destination refusal |
| `test_real_documentation_mcp_through_the_production_proxy` | X | `tests/products/hull-jade/test_network_runtime_agent.py`: a real external host (opt-in) |
| `test_restricted_hardening_identity_and_proxy_readiness` | CXAOP | reference: `test_restricted_hardening_identity_and_proxy_readiness` |
| `test_stalled_proxy_cleanup_keeps_exit_status_and_deadline` | CXAOP | reference: `test_stalled_proxy_cleanup_keeps_exit_status_and_deadline` |
| `test_tampered_bootstrap_fails_before_application` | CXAOP | reference: `test_tampered_bootstrap_fails_before_application` |
| `test_tls_destination_binding_controlled_profiles` | CXAOP | `tests/products/<name>/test_network_runtime_agent.py` for C, X, A, O and P: the agent's real policy profiles and hosts; the reference case of the same name binds the fixture's |
| `test_toolchain_added_during_offline_session_without_network` | CXAOP | reference: `test_toolchain_added_during_offline_session_without_network` |
| `test_unsafe_policy_and_missing_proxy_image_fail_before_agent` | CXAOP | reference: `test_unsafe_policy_and_missing_proxy_image_fail_before_agent` |
| `test_windows_workspace_ordinary_files_and_restricted_modes` | CXAOP | reference: `test_windows_workspace_ordinary_files_and_restricted_modes` |

### Cases added to `tests/test_network_runtime.py` since the cutover

These cases have no pre-cutover counterpart: the monorepo added the `mirror`, `audited` and
local endpoint modes, the project ACLs and the storage classes.

| Case | Class | Covers |
| --- | --- | --- |
| `test_fixture_installation_holds_every_qualified_file` | `NetworkRuntimeInstallation` | the synthetic installation of the fixture agent holds every qualified shared file |
| `test_mirror_connect_frontend_admits_only_its_allowlist_and_records_tunnels` | `NetworkRuntime` | a `mirror` session runs the CONNECT frontend, which admits only its allowlist and records the tunnels |
| `test_audited_session_public_tls_denials_mirror_local_and_summary` | `NetworkRuntime` | an `audited` session: public TLS, denials, the mirror, local endpoints and the netlog summary |
| `test_local_endpoints_stream_https_literal_and_denials_through_production_proxy` | `NetworkRuntime` | local endpoints stream HTTPS and literal addresses and are denied outside their declaration, through the production proxy |
| `test_project_acl_reads_are_confined_and_recorded` | `NetworkRuntime` | project ACL reads stay confined to their rules and are recorded |
| `test_mirror_repository_refresh_in_nested_systemd_and_builds` | `NetworkRuntime` | repository refresh through the mirror inside nested systemd containers and builds |
| `test_guarded_storage_classes_landlock_and_readonly_agents` | `NetworkRuntime` | the storage classes under Landlock: reduced tmpfs capacities, guest-backed home and scratch, and read-only agents |

## Runtime cases

Measured at the heads of 2026-12-24 (change `share-common-runtime-tests`):
`hull-core` `4951b49`; `hull-amber` `a10c33b`; `hull-jade` `857e4a2`;
`hull-cobalt` `ae3ae82`; `hull-slate` `d52a0f6`; `hull-quartz` `29ef2c3`;
`hull-opal` `d11c68e`. Repository letters: S `hull-core`, C `hull-amber`,
X `hull-jade`, A `hull-cobalt`, O `hull-slate`, P `hull-quartz`, R `hull-opal`.
Inventory: 74 distinct case names (S 22, C 19, X 17, A 21, O 23, P 19, R 8).

`tests/common_runtime_cases.py` defines `CommonRuntimeTests` and
`tests/engine_runtime_cases.py` defines `SessionEngineTests`. `tests/test_runtime.py`
is the `hull-core` file. Each agent product has its own
`tests/products/<name>/test_runtime_agent.py` for product-specific runtime cases.
Those files normally import the shared classes so the default runner mode runs
them against that product's image. `hull-jasper/test_runtime_agent.py` contains
only Jasper-specific runtime assertions because `tests/test_runtime.py` already
runs `CommonRuntimeTests` and `SessionEngineTests`; Jasper must not import or
duplicate either shared class. `hull-core` keeps only the three `image` cases in its
`RuntimeTests` of `tests/test_runtime.py`:
`test_build_context_excludes_sensitive_and_unrelated_files`,
`test_image_smoke_both_state_modes` and
`test_bash_arguments_and_status_without_tty`. Classes are `shared`,
`shared (profile)`, `image` and `agent`; outcomes are `moved`, `dropped`,
`kept`, `split` and `folded in as a new case`.

| Case | Repositories | Class | Outcome | Shared case |
| --- | --- | --- | --- | --- |
| `test_account_session_has_no_bus_and_uses_file_tokens` | A | agent | kept | none |
| `test_acli_plugin_guest_cache_is_writable_executable_and_warm` | R | shared (profile) | dropped | `test_profile_cache_and_scratch_directories` |
| `test_antigravity_settings_win_over_toolchain_variables` | A | shared (profile) | split: the `AGY_CLI_DISABLE_AUTO_UPDATE=true` session value stays (agent) | `test_toolchain_cannot_set_agent_variables` |
| `test_bash_arguments_and_status_without_tty` | S | image | kept in `hull-core` | none |
| `test_both_state_modes` | R | agent | kept: it runs the ACLI login gate in both state modes | none |
| `test_bounded_signal_shutdown_preserves_other_session` | SC | shared | moved (S), dropped (C) | `test_bounded_signal_shutdown_preserves_other_session` |
| `test_build_context` | O | image | kept | none |
| `test_build_context_allows_only_required_inputs` | A | image | kept | none |
| `test_build_context_excludes_sensitive_and_unknown_inputs` | XP | image | kept | none |
| `test_build_context_excludes_sensitive_and_unrelated_files` | SC | image | kept | none |
| `test_ca_mount_and_environment` | SC | shared (profile) | moved (S), dropped (C) | `test_ca_mount_and_environment` |
| `test_concurrent_reservation_with_stopped_container` | XOP | shared | folded in as a new case, dropped | `test_concurrent_reservation_with_stopped_container` |
| `test_connection_defaults_are_cleared_without_an_engine` | A | shared | dropped, `DOCKER_HOST` folded in | `test_image_environment_defaults_are_cleared_and_delegation_is_refused` |
| `test_containerized_caller_and_leftover_delegation_refusal` | P | shared | dropped; the refusal is covered | `test_containerized_caller_with_remapped_socket`, `test_image_environment_defaults_are_cleared_and_delegation_is_refused` |
| `test_containerized_caller_with_remapped_socket` | XO | shared | folded in as a new case, dropped | `test_containerized_caller_with_remapped_socket` |
| `test_declared_runtime_limits_and_owned_id` | P | shared | dropped | `test_effective_hardening_and_budgets_in_every_unrestricted_variant` |
| `test_effective_hardening_and_budgets` | XAOP | shared | dropped | `test_effective_hardening_and_budgets_in_every_unrestricted_variant` |
| `test_effective_hardening_and_budgets_in_every_unrestricted_variant` | SC | shared (profile) | moved (S), dropped (C) | `test_effective_hardening_and_budgets_in_every_unrestricted_variant` |
| `test_exit_code_and_concurrent_sessions` | SCA | shared | moved (S), dropped (CA) | `test_exit_code_and_concurrent_sessions` |
| `test_explicit_temporary_mounts` | A | shared (profile) | dropped | `test_explicit_temporary_mounts_and_lifecycle` |
| `test_explicit_temporary_mounts_and_lifecycle` | SC | shared (profile) | moved (S), dropped (C) | `test_explicit_temporary_mounts_and_lifecycle` |
| `test_gitconfig_is_never_mounted_and_skills_are_an_opt_in` | P | shared (profile) | dropped, `.gitconfig` folded in | `test_mount_boundary_identity_and_persistence`, `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` |
| `test_global_skills_are_read_only_only_on_exact_opt_in` | R | shared (profile) | dropped | `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` |
| `test_home_layout_tools_and_isolated_state` | P | shared (profile) | split: the tool list and the `fd` search stay (image) | `test_shared_state_ephemeral_home_ignores_image_layer_leftovers`, `test_isolated_profiles_do_not_import_or_merge`, `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` |
| `test_identity_storage_hardening_and_ephemeral_lifetime` | P | shared (profile) | dropped | `test_mount_boundary_identity_and_persistence` |
| `test_image_and_mount_boundaries` | X | shared | dropped | `test_mount_boundary_identity_and_persistence` |
| `test_image_default_host_is_removed` | O | shared | dropped | `test_image_environment_defaults_are_cleared_and_delegation_is_refused` |
| `test_image_environment_defaults_are_cleared_and_delegation_is_refused` | SC | shared (profile) | moved (S), dropped (C) | `test_image_environment_defaults_are_cleared_and_delegation_is_refused` |
| `test_image_smoke` | A | image | kept | none |
| `test_image_smoke_both_state_modes` | SC | image | kept | none |
| `test_isolated_profiles_do_not_import_or_merge` | SC | shared (profile) | moved (S), dropped (C) | `test_isolated_profiles_do_not_import_or_merge` |
| `test_isolated_state_persists` | O | shared (profile) | dropped | `test_isolated_profiles_do_not_import_or_merge` |
| `test_lifetime_limit` | O | shared | dropped | `test_session_lifetime_limit_and_early_exit` |
| `test_mount_boundary_identity_and_persistence` | SC | shared (profile) | moved (S), dropped (C) | `test_mount_boundary_identity_and_persistence` |
| `test_mount_boundary_identity_and_state` | A | shared (profile) | dropped | `test_mount_boundary_identity_and_persistence` |
| `test_mounts_state_identity_and_entrypoint` | O | shared (profile) | split: the `.claude` refusal, provider forwarding, XDG bases and the versioned image smoke stay (agent, image) | `test_mount_boundary_identity_and_persistence`, `test_profile_cache_and_scratch_directories` |
| `test_native_help_and_api_missing_key_without_tty` | A | agent | kept | none |
| `test_native_help_and_version_without_tty` | C | agent | kept | none |
| `test_native_lifetime_timeout` | P | shared | dropped | `test_session_lifetime_limit_and_early_exit` |
| `test_native_pi_help_version_npm_git_and_no_bun` | P | agent | kept | none |
| `test_nonterminal_input_exit_status_and_pty` | XOP | shared | folded in as a new case, dropped | `test_nonterminal_input_exit_status_and_pty` |
| `test_openspec_is_not_bundled_in_the_image` | R | image | dropped | `test_effective_hardening_and_budgets_in_every_unrestricted_variant` |
| `test_opentui_renderer` | O | agent | kept | none |
| `test_owned_cleanup_leaves_no_session` | R | shared (profile) | dropped | `test_exit_code_and_concurrent_sessions` |
| `test_private_state_and_readonly_mode` | P | shared (profile) | dropped | `test_runtime_permissions_are_measured_separately`, `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` |
| `test_process_limit_enforced` | OP | shared | dropped | `test_effective_hardening_and_budgets_in_every_unrestricted_variant` |
| `test_process_rlimit_counts_per_container` | SCXAOP | shared | moved (S), dropped (CXAOP) | `test_process_rlimit_counts_per_container` |
| `test_pseudo_terminals_and_device_masks` | SCXAOP | shared | moved (S), dropped (CXAOP) | `test_pseudo_terminals_and_device_masks` |
| `test_read_only_state` | O | shared (profile) | dropped | `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` |
| `test_real_worktree_and_outside_metadata` | SCA | shared | moved (S), dropped (CA) | `test_real_worktree_and_outside_metadata` |
| `test_real_worktrees` | XO | shared | dropped | `test_real_worktree_and_outside_metadata` |
| `test_runtime_file_modes_by_execution_path` | A | shared (profile) | dropped | `test_runtime_permissions_are_measured_separately` |
| `test_runtime_permissions_are_measured_separately` | SC | shared (profile) | moved (S), dropped (C) | `test_runtime_permissions_are_measured_separately` |
| `test_sensitive_home_refused` | OP | shared | dropped | `test_sensitive_workspace_refused_before_engine` |
| `test_sensitive_workspace_refused_before_engine` | SCXA | shared | moved (S), dropped (CXA) | `test_sensitive_workspace_refused_before_engine` |
| `test_session_carries_only_the_ownership_label` | O | shared (profile) | folded in as a new case, dropped | `test_session_carries_only_the_ownership_label` |
| `test_session_lifetime_limit_and_early_exit` | SCXA | shared | moved (S), dropped (CXA) | `test_session_lifetime_limit_and_early_exit` |
| `test_shared_acli_config_is_writable_and_image_home_is_clean` | R | shared (profile) | dropped, folded in | `test_mount_boundary_identity_and_persistence`, `test_shared_state_ephemeral_home_ignores_image_layer_leftovers` |
| `test_shared_gemini_state_is_the_default` | A | shared (profile) | dropped | `test_isolated_profiles_do_not_import_or_merge` |
| `test_shared_state_ephemeral_home_ignores_image_layer_leftovers` | S | shared (profile) | moved | `test_shared_state_ephemeral_home_ignores_image_layer_leftovers` |
| `test_shell_mode_is_independent_of_the_application` | R | shared | dropped | `test_nonterminal_input_exit_status_and_pty` |
| `test_signal_delivery_owned_cleanup_and_stubborn_process` | XOP | shared | dropped, signal receipt folded in | `test_bounded_signal_shutdown_preserves_other_session`, `test_concurrent_reservation_with_stopped_container` |
| `test_state_and_all_ephemeral_locations` | X | shared (profile) | dropped | `test_mount_boundary_identity_and_persistence`, `test_explicit_temporary_mounts_and_lifecycle` |
| `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` | S | shared (profile) | moved | `test_storage_classes_cache_scratch_overlays_readonly_and_agents_dir` |
| `test_stubborn_shutdown_preserves_unrelated_container` | A | shared | dropped | `test_bounded_signal_shutdown_preserves_other_session` |
| `test_tmpfs_capacities_noexec_and_exhaustion` | X | shared (profile) | dropped, `ENOSPC` folded in | `test_explicit_temporary_mounts_and_lifecycle` |
| `test_toolchain_library_can_be_omitted` | SCXAOP | shared | moved (S), dropped (CXAOP) | `test_toolchain_library_can_be_omitted` |
| `test_toolchain_library_sources_environment_and_read_only_mount` | SCXAOP | shared | moved (S), dropped (CXAOP) | `test_toolchain_library_sources_environment_and_read_only_mount` |
| `test_toolchain_state_persists_between_shared_sessions` | S | shared | moved | `test_toolchain_state_persists_between_shared_sessions` |
| `test_tools_and_codex_sandbox_without_capabilities` | X | agent | kept | none |
| `test_tools_without_capabilities` | AO | image | kept | none |
| `test_unauthenticated_version_and_argument_boundaries` | R | agent | kept | none |
| `test_version` | O | agent | kept | none |
| `test_yolo_resolved_permission` | O | agent | kept | none |

### Differences and outcomes

**Folded in:**

- `test_image_environment_defaults_are_cleared_and_delegation_is_refused`:
  an image `DOCKER_HOST` default is cleared too (A).
- `test_explicit_temporary_mounts_and_lifecycle`: a full `/tmp` fails with
  `ENOSPC` (X); the shared-state `/hull-home` mount follows the profile's
  `exec_tmp` for execution, mode 0700, is not tmpfs and is ephemeral (C, X).
- `test_mount_boundary_identity_and_persistence`: `shared_dirs` entries
  persist across sessions (O, R); host `~/.gitconfig` is never mounted (P).
- `test_shared_state_ephemeral_home_ignores_image_layer_leftovers`: the
  image home stays clean around shared directories (R).
- `test_bounded_signal_shutdown_preserves_other_session`: the application
  receives the forwarded signal and writes a receipt (X, O, P).
- `test_nonterminal_input_exit_status_and_pty`: `--hull-shell -c` argument
  boundaries (R, S).
- `test_profile_cache_and_scratch_directories`: guest cache entries are warm,
  executable only with `exec`, and absent from host state; scratch entries
  are per-session and absent from host state (O, R).
- `test_containerized_caller_with_remapped_socket`: a remapped Unix launch
  socket gives the nested session no socket, no `CONTAINER_HOST` and no
  `DOCKER_HOST` while keeping file ownership; it skips without a Unix launch
  service (X, O, P).
- `test_concurrent_reservation_with_stopped_container`: a stopped `-08`
  container stays untouched while two sessions take `-9` and `-10` (X, O, P).
- `test_session_carries_only_the_ownership_label`: the session carries only
  `<namespace>.session` and no owned container remains after exit (O).
- `test_toolchain_cannot_set_agent_variables`: toolchain recipes cannot set
  `config_dir_env` or the first full `protected_env` name, and the session keeps
  the launcher's configuration value (A, generalized).

**Kept in the product tree:**

- A: the `AGY_CLI_DISABLE_AUTO_UPDATE=true` fixed session value stays in the
  agent case; `Profile` does not expose the agent part's session environment.
- P: the tool list, `fd` version/search and versioned image smoke stay in the
  image case.
- O: the `.claude` refusal, provider forwarding, XDG bases and versioned image
  smoke stay in the agent/image case.
- Kept `agent` and `image` rows remain in the product tree `RuntimeTests`.

**Dropped:**

- Harness and naming differences: agent-named state roots, project names,
  product tree helper methods (`self.engine`, `self.pipe_shell`, `self.piped`,
  `self.start_shell`, `self.unique_project`, `self.owned_ids`, `self.launch_socket`),
  local temporary paths, alternate build/commit helpers, comments and wording.
- Duplicate assertions already covered by another shared case (hardening and
  budgets, identity/storage, isolated-state/cache, lifecycle/PTY, signal/cleanup,
  read-only/global skills and mount/temp-state checks).
- Agent-only smoke commands and image/agent assertions in dropped copies
  (agent CLI versions and capabilities); they stay covered by kept product cases
  or image smoke scripts.


#### hull-jasper

`tests/products/hull-jasper/` has six product-specific files:

- `test_image_pins_agent.py` validates dynamic CPython and Mistral Vibe pins, both
  architecture URLs and digests, curl and pip build-CA handling, and negative recipe
  mutations.
- `test_wrapper_agent.py` exercises the assembled wrapper with fake Podman across
  all five network modes, approval bypass scoping, fixed and provider-only Vibe
  variables, API-key admission, state conflicts, the optional agents mount, and
  stale runtime revisions.
- `test_setup_wrapper_agent.py` covers account/API setup and preferences, including
  PTY readiness output and the `mistral-account --setup` login instruction.
- `test_runtime_agent.py` checks the real build-context allowlist and fixed runtime
  controls through the assembled wrapper, including the pinned `vibe --version`
  and noexec `/tmp`.
- `test_setup_runtime_agent.py` exercises the product's opt-in setup-runtime cases.
- `test_network_runtime_agent.py` checks exact policy inventories and, with
  `HULL_RUNTIME_TESTS=1`, launches credential-free account/API sessions through the
  production guard, relay, and proxy to check allowed and denied destinations and
  fixed environment controls.

## Product runner image prerequisites

`product-tests.py --build` prepares runtime, engine and guard toolchain per
selected product. Every runner mode requires runtime. Runtime, network and
qualification additionally require engine and toolchain. Guard and guard-idle
require toolchain. Wrapper, setup, setup-runtime, network-feasibility,
network-policy and mux require runtime only. Preflight checks complete modes
with `-k` and reports every missing image before assembly. Setup-runtime may
reuse optional auxiliary images and otherwise exercises setup preparation.
Disposable proxy/provider/sample fixture builds remain suite-owned.

The runner forwards nonempty product engine overrides and the resolved
`HULL_GUARD_TOOLCHAIN` for runtime, network and qualification. Guard modes
forward the inspected immutable toolchain identity and retain their opt-in
flags. `test_product_tests` covers resolution, preparation failures, shell-safe
commands, every mode prerequisite and runner forwarding. `test_release_run`
covers preparation before entries, three identities per product and failure
isolation. `test_areas` checks checklist compatibility.
