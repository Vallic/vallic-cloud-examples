# Scrubs people out of a database that arrived from somewhere else.
#
# `bin/rails sanitize`, called from .vallic/commands/sanitization.yml, which
# the platform runs after a copy or a restore into staging or development —
# never on production.
#
# https://docs.vallic.com/backup-storage#sanitising-what-arrives
desc "Scrub the tables that hold people"
task sanitize: :environment do
  abort "Refusing to sanitise production." if ENV["VALLIC_ENVIRONMENT_TYPE"] == "production"

  # Your own tables that hold people; these are the ones Rails 8's
  # authentication generator makes. A failing statement exits non-zero, which
  # stops the rest and fails the task.
  ActiveRecord::Base.transaction do
    ActiveRecord::Base.connection.execute("UPDATE users SET email_address = 'user' || id || '@example.test'")
    # Nobody stays signed in to the copy with production's sessions.
    ActiveRecord::Base.connection.execute("DELETE FROM sessions")
  end

  puts "Sanitised."
end
